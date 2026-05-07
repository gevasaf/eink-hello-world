/*
 * hello_eink.ino
 *
 * Hello World for Seeed Studio XIAO 7.5" ePaper Panel
 * Hardware: XIAO ESP32-C3 + 800x480 UC8179 (GDEY075T7) ePaper
 *
 * Required Arduino libraries (install via Library Manager):
 *   - GxEPD2  by ZinggJM
 *   - Adafruit GFX Library
 *
 * Board: "XIAO_ESP32C3" (add via Boards Manager:
 *   https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json)
 *
 * Pin mapping (XIAO ESP32-C3 <-> ePaper driver board):
 *   SCK   D8  (GPIO8)   <- SPI clock (hardware SPI)
 *   MOSI  D10 (GPIO10)  <- SPI data  (hardware SPI)
 *   CS    D1  (GPIO3)
 *   DC    D3  (GPIO5)
 *   RST   D2  (GPIO4)
 *   BUSY  D4  (GPIO6)
 *
 * If the display doesn't respond, check these pin numbers against the
 * silkscreen on your driver board and adjust the #defines below.
 */

#include <GxEPD2_BW.h>
#include <Fonts/FreeMonoBold18pt7b.h>
#include <Fonts/FreeMonoBold9pt7b.h>

// ---- Pin definitions (adjust if your board differs) --------------------
#define EPD_CS   D1   // GPIO3
#define EPD_DC   D3   // GPIO5
#define EPD_RST  D2   // GPIO4
#define EPD_BUSY D4   // GPIO6
// ------------------------------------------------------------------------

// 7.5" 800x480, UC8179 (GD7965) controller
GxEPD2_BW<GxEPD2_750_GDEY075T7, GxEPD2_750_GDEY075T7::HEIGHT> display(
  GxEPD2_750_GDEY075T7(EPD_CS, EPD_DC, EPD_RST, EPD_BUSY)
);

static const char TITLE[] = "Hello, World!";
static const char SUBTITLE[] = "Seeed XIAO 7.5\" ePaper";

void setup() {
  Serial.begin(115200);

  display.init(115200);
  display.setRotation(0);   // landscape, connector at bottom
  display.setFullWindow();

  display.firstPage();
  do {
    drawContent();
  } while (display.nextPage());

  display.hibernate();      // cut power to display controller
  Serial.println("Done.");
}

void loop() {}

// ---------------------------------------------------------------------------

void drawContent() {
  int16_t  tbx, tby;
  uint16_t tbw, tbh;

  display.fillScreen(GxEPD_WHITE);
  display.setTextColor(GxEPD_BLACK);

  // Outer border (2 px wide)
  display.drawRect(8,  8,  display.width() - 16, display.height() - 16, GxEPD_BLACK);
  display.drawRect(10, 10, display.width() - 20, display.height() - 20, GxEPD_BLACK);

  // Title — centred vertically, slightly above middle
  display.setFont(&FreeMonoBold18pt7b);
  display.getTextBounds(TITLE, 0, 0, &tbx, &tby, &tbw, &tbh);
  uint16_t cx = (display.width()  - tbw) / 2 - tbx;
  uint16_t cy = (display.height() / 2)   - tbh / 2 - tby - 20;
  display.setCursor(cx, cy);
  display.print(TITLE);

  // Subtitle — just below title
  display.setFont(&FreeMonoBold9pt7b);
  display.getTextBounds(SUBTITLE, 0, 0, &tbx, &tby, &tbw, &tbh);
  cx = (display.width() - tbw) / 2 - tbx;
  display.setCursor(cx, cy + 50);
  display.print(SUBTITLE);

  // Decorative horizontal rule under subtitle
  uint16_t ruleY = cy + 75;
  uint16_t ruleX = (display.width() - 300) / 2;
  display.drawFastHLine(ruleX, ruleY, 300, GxEPD_BLACK);
}
