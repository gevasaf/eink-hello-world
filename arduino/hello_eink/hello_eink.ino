/*
 * hello_eink.ino
 *
 * Left panel : "Hello, World!"
 * Right panel: Tel Aviv live weather (OpenWeatherMap)
 *
 * Hardware : Seeed XIAO 7.5" ePaper Panel (XIAO ESP32-C3 + 800x480 UC8179)
 *
 * Required libraries (Arduino Library Manager):
 *   - GxEPD2          by ZinggJM
 *   - Adafruit GFX Library
 *   - ArduinoJson     by Benoit Blanchon
 *
 * Board: XIAO_ESP32C3
 *
 * Pin map (confirmed from Seeed wiki):
 *   SCK   D8  (GPIO8)   hardware SPI
 *   MOSI  D10 (GPIO10)  hardware SPI
 *   CS    D1  (GPIO3)
 *   DC    D3  (GPIO5)
 *   RST   D0  (GPIO2)
 *   BUSY  D2  (GPIO4)
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <GxEPD2_BW.h>
#include <Fonts/FreeMonoBold18pt7b.h>
#include <Fonts/FreeMonoBold9pt7b.h>

// ---- Credentials — fill in before flashing --------------------------------
#define WIFI_SSID   "your_wifi_ssid"
#define WIFI_PASS   "your_wifi_password"
#define OWM_API_KEY "your_openweathermap_api_key"
// Get a free key at https://openweathermap.org/api
// ---------------------------------------------------------------------------

#define OWM_URL \
  "http://api.openweathermap.org/data/2.5/weather" \
  "?q=Tel%20Aviv&appid=" OWM_API_KEY "&units=metric"

// ---- ePaper pins ----------------------------------------------------------
#define EPD_CS   D1
#define EPD_DC   D3
#define EPD_RST  D0
#define EPD_BUSY D2

GxEPD2_BW<GxEPD2_750_GDEY075T7, GxEPD2_750_GDEY075T7::HEIGHT> display(
  GxEPD2_750_GDEY075T7(EPD_CS, EPD_DC, EPD_RST, EPD_BUSY)
);

// ---- Display geometry -----------------------------------------------------
static const int W  = 800;
static const int H  = 480;
static const int DX = W / 2;   // divider x

// ---- Weather data ---------------------------------------------------------
struct Weather {
  float temp;
  float feels_like;
  int   humidity;
  float wind_mps;
  char  description[48];
  int   condition_id;   // OWM condition code (800=clear, 5xx=rain, …)
  bool  valid;
};

// ---------------------------------------------------------------------------

void setup() {
  Serial.begin(115200);

  Weather wx = fetchWeather();

  display.init(115200);
  display.setRotation(0);
  display.setFullWindow();

  display.firstPage();
  do {
    drawAll(wx);
  } while (display.nextPage());

  display.hibernate();
  Serial.println("Done.");
}

void loop() {}

// ===========================================================================
// Network
// ===========================================================================

Weather fetchWeather() {
  Weather wx = {};

  Serial.print("WiFi connecting");
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  for (int i = 0; i < 20 && WiFi.status() != WL_CONNECTED; i++) {
    delay(500);
    Serial.print('.');
  }
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("\nWiFi failed");
    return wx;
  }
  Serial.println(" connected");

  HTTPClient http;
  http.begin(OWM_URL);
  int code = http.GET();
  if (code != 200) {
    Serial.printf("HTTP %d\n", code);
    http.end();
    return wx;
  }

  JsonDocument doc;
  deserializeJson(doc, http.getString());
  http.end();

  wx.temp        = doc["main"]["temp"].as<float>();
  wx.feels_like  = doc["main"]["feels_like"].as<float>();
  wx.humidity    = doc["main"]["humidity"].as<int>();
  wx.wind_mps    = doc["wind"]["speed"].as<float>();
  wx.condition_id= doc["weather"][0]["id"].as<int>();
  strlcpy(wx.description, doc["weather"][0]["description"] | "unknown",
          sizeof(wx.description));
  wx.valid = true;

  Serial.printf("%.1f°C  %s\n", wx.temp, wx.description);
  return wx;
}

// ===========================================================================
// Drawing
// ===========================================================================

void drawAll(const Weather& wx) {
  display.fillScreen(GxEPD_WHITE);

  // Outer border
  display.drawRect(8,  8,  W - 16, H - 16, GxEPD_BLACK);
  display.drawRect(10, 10, W - 20, H - 20, GxEPD_BLACK);

  // Centre divider
  display.drawFastVLine(DX, 18, H - 36, GxEPD_BLACK);

  drawHelloPanel();
  drawWeatherPanel(wx);
}

// ---- Left panel -----------------------------------------------------------

void drawHelloPanel() {
  int16_t  tbx, tby;
  uint16_t tbw, tbh;

  display.setFont(&FreeMonoBold18pt7b);
  const char* title = "Hello, World!";
  display.getTextBounds(title, 0, 0, &tbx, &tby, &tbw, &tbh);
  int cx = (DX - tbw) / 2 - tbx;
  int cy = H / 2 - tbh - 10 - tby;
  display.setCursor(cx, cy);
  display.setTextColor(GxEPD_BLACK);
  display.print(title);

  display.setFont(&FreeMonoBold9pt7b);
  const char* sub = "Seeed XIAO 7.5\" ePaper";
  display.getTextBounds(sub, 0, 0, &tbx, &tby, &tbw, &tbh);
  display.setCursor((DX - tbw) / 2 - tbx, cy + 50);
  display.print(sub);

  // short rule
  int ruleX = (DX - 200) / 2;
  display.drawFastHLine(ruleX, cy + 75, 200, GxEPD_BLACK);
}

// ---- Right panel ----------------------------------------------------------

void drawWeatherPanel(const Weather& wx) {
  int ox = DX + 8;   // right panel left edge (after divider gap)
  int pw = W - ox - 18;

  display.setFont(&FreeMonoBold9pt7b);
  display.setTextColor(GxEPD_BLACK);

  // City header
  const char* city = "Tel Aviv";
  int16_t tbx, tby; uint16_t tbw, tbh;
  display.getTextBounds(city, 0, 0, &tbx, &tby, &tbw, &tbh);
  display.setCursor(ox + (pw - tbw) / 2 - tbx, 50);
  display.print(city);

  // Weather icon (centred, top of right panel)
  int iconCX = ox + pw / 2;
  int iconCY = 165;
  if (wx.valid)
    drawWeatherIcon(iconCX, iconCY, 60, wx.condition_id);
  else
    drawQuestionMark(iconCX, iconCY, 50);

  // Temperature
  char tempStr[16];
  if (wx.valid) snprintf(tempStr, sizeof(tempStr), "%.0f°C", wx.temp);
  else          strlcpy(tempStr, "--°C", sizeof(tempStr));

  display.setFont(&FreeMonoBold18pt7b);
  display.getTextBounds(tempStr, 0, 0, &tbx, &tby, &tbw, &tbh);
  display.setCursor(ox + (pw - tbw) / 2 - tbx, 270);
  display.print(tempStr);

  // Description
  display.setFont(&FreeMonoBold9pt7b);
  const char* desc = wx.valid ? wx.description : "no data";
  display.getTextBounds(desc, 0, 0, &tbx, &tby, &tbw, &tbh);
  display.setCursor(ox + (pw - tbw) / 2 - tbx, 310);
  display.print(desc);

  // Details row
  if (wx.valid) {
    char line1[32], line2[32];
    snprintf(line1, sizeof(line1), "Feels %.0f°C", wx.feels_like);
    snprintf(line2, sizeof(line2), "Hum %d%%  Wind %.1fm/s", wx.humidity, wx.wind_mps);

    display.getTextBounds(line1, 0, 0, &tbx, &tby, &tbw, &tbh);
    display.setCursor(ox + (pw - tbw) / 2 - tbx, 350);
    display.print(line1);

    display.getTextBounds(line2, 0, 0, &tbx, &tby, &tbw, &tbh);
    display.setCursor(ox + (pw - tbw) / 2 - tbx, 380);
    display.print(line2);
  }
}

// ===========================================================================
// Weather icons (drawn with primitives, B&W)
// ===========================================================================

void drawWeatherIcon(int cx, int cy, int r, int cid) {
  if (cid == 800)              { drawSun(cx, cy, r);           return; }
  if (cid >= 801 && cid<=802)  { drawPartlyCloudy(cx, cy, r);  return; }
  if (cid >= 803 && cid<=804)  { drawCloud(cx, cy, r);         return; }
  if (cid >= 200 && cid < 300) { drawThunderstorm(cx, cy, r);  return; }
  if (cid >= 300 && cid < 600) { drawRain(cx, cy, r);          return; }
  if (cid >= 600 && cid < 700) { drawSnow(cx, cy, r);          return; }
  // atmosphere / unknown
  drawMist(cx, cy, r);
}

void drawSun(int cx, int cy, int r) {
  display.fillCircle(cx, cy, r / 2, GxEPD_BLACK);
  display.fillCircle(cx, cy, r / 2 - 4, GxEPD_WHITE);
  // rays
  for (int a = 0; a < 360; a += 45) {
    float rad = a * PI / 180.0;
    int x1 = cx + (r / 2 + 4) * cos(rad);
    int y1 = cy + (r / 2 + 4) * sin(rad);
    int x2 = cx + r * cos(rad);
    int y2 = cy + r * sin(rad);
    display.drawLine(x1, y1, x2, y2, GxEPD_BLACK);
    display.drawLine(x1+1, y1, x2+1, y2, GxEPD_BLACK);
  }
  display.fillCircle(cx, cy, r / 3, GxEPD_BLACK);
}

void drawCloud(int cx, int cy, int r) {
  int br = r * 5 / 12;
  display.fillCircle(cx - br,     cy,          br,     GxEPD_BLACK);
  display.fillCircle(cx + br,     cy,          br,     GxEPD_BLACK);
  display.fillCircle(cx,          cy - br / 2, br * 3 / 2, GxEPD_BLACK);
  display.fillRect(cx - 2*br, cy, 4*br, br, GxEPD_BLACK);
  // hollow out to give outline feel
  int ir = br - 3;
  display.fillCircle(cx - br,     cy,          ir,     GxEPD_WHITE);
  display.fillCircle(cx + br,     cy,          ir,     GxEPD_WHITE);
  display.fillCircle(cx,          cy - br / 2, ir + br/2 - 3, GxEPD_WHITE);
  display.fillRect(cx - 2*br + 3, cy + 3, 4*br - 6, br - 3, GxEPD_WHITE);
}

void drawPartlyCloudy(int cx, int cy, int r) {
  drawSun(cx - r / 4, cy - r / 4, r * 3 / 5);
  drawCloud(cx + r / 5, cy + r / 5, r * 3 / 5);
}

void drawRain(int cx, int cy, int r) {
  drawCloud(cx, cy - r / 5, r * 4 / 5);
  int drops = 5;
  for (int i = 0; i < drops; i++) {
    int dx = cx - r / 2 + i * (r / (drops - 1));
    int dy = cy + r / 3 + (i % 2) * 8;
    display.drawLine(dx, dy, dx - 4, dy + 10, GxEPD_BLACK);
    display.drawLine(dx+1, dy, dx - 3, dy + 10, GxEPD_BLACK);
  }
}

void drawThunderstorm(int cx, int cy, int r) {
  drawCloud(cx, cy - r / 4, r * 4 / 5);
  // lightning bolt
  int bx = cx, by = cy + r / 5;
  display.fillTriangle(bx - 10, by,  bx + 5, by,  bx, by + 18, GxEPD_BLACK);
  display.fillTriangle(bx,      by + 12, bx + 14, by + 12, bx + 4, by + 30, GxEPD_BLACK);
}

void drawSnow(int cx, int cy, int r) {
  // six-armed snowflake
  for (int a = 0; a < 360; a += 60) {
    float rad = a * PI / 180.0;
    int x2 = cx + r * cos(rad);
    int y2 = cy + r * sin(rad);
    display.drawLine(cx, cy, x2, y2, GxEPD_BLACK);
    display.drawLine(cx+1, cy, x2+1, y2, GxEPD_BLACK);
  }
  display.fillCircle(cx, cy, r / 6, GxEPD_BLACK);
}

void drawMist(int cx, int cy, int r) {
  for (int i = -2; i <= 2; i++) {
    int y = cy + i * (r / 4);
    display.drawLine(cx - r, y, cx + r, y, GxEPD_BLACK);
    display.drawLine(cx - r, y+1, cx + r, y+1, GxEPD_BLACK);
  }
}

void drawQuestionMark(int cx, int cy, int r) {
  display.drawCircle(cx, cy, r, GxEPD_BLACK);
  display.setFont(&FreeMonoBold18pt7b);
  display.setCursor(cx - 10, cy + 12);
  display.print("?");
}
