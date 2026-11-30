/*
  StrobeTuner LCD: a simple test version for an ESP32-S3 board.

  - Two LEDs flash at the note frequency (same strobe engine as the full tuner).
  - A JHD162A (HD44780, 16x2) display shows the note.
  - One button selects the next note. After the last note, it goes back to the first.
    The BOOT button on the board does the same.

  Wiring: docs/lcd-button-wiring.svg
    LED1 red   GPIO7  -> 100R -> LED -> GND
    LED2 green GPIO4  -> 100R -> LED -> GND
    Button     GPIO5  -> button -> GND (internal pull-up)
    LCD RS 15, E 17, D4 9, D5 10, D6 11, D7 12, RW -> GND,
        VSS -> GND, VDD -> 5V, V0 -> 1.5k -> GND (contrast), A -> 100R -> 5V, K -> GND.
    The LCD runs on 5 V. RW is tied to GND, so the LCD never drives 5 V into the
    ESP32. The 3.3 V outputs are high enough for the LCD inputs.

  Serial (115200): next, prev.

  src/strobe_math.h is a copy of ../strobetuner_esp32s2/src/core/strobe_math.h.
*/

#include <Arduino.h>
#include <math.h>
#include "driver/gptimer.h"
#include "driver/gpio.h"
#include "src/strobe_math.h"

// ---- Pins (all on the left header of an ESP32-S3-DevKitC-1) --------------------
static const gpio_num_t LED1_PIN = GPIO_NUM_7;   // red
static const gpio_num_t LED2_PIN = GPIO_NUM_4;   // green
static const int BTN_PIN = 5, BOOT_BTN = 0;
static const int LCD_RS = 15, LCD_E = 17;
static const int LCD_D[4] = {9, 10, 11, 12};     // D4..D7

// ---- Notes -----------------------------------------------------------------------
// Guitar standard tuning, low string first. Change this list for other notes.
struct Note { const char *name; int midi; int string; };
static const Note NOTES[] = {
  {"E2", 40, 6}, {"A2", 45, 5}, {"D3", 50, 4},
  {"G3", 55, 3}, {"B3", 59, 2}, {"E4", 64, 1},
};
static const int NOTE_COUNT = sizeof(NOTES) / sizeof(NOTES[0]);
static const double A4_HZ = 440.0;
// LED on-time as a share of the period. A fixed share gives the same average
// brightness on every note. Higher = brighter, but the string looks more blurred.
static const double FLASH_DUTY = 0.04;
static int noteIdx = 0;

static double noteHz(int midi) { return A4_HZ * pow(2.0, (midi - 69) / 12.0); }

// ---- Strobe engine (hardware timer ISR) ------------------------------------------
static gptimer_handle_t gTimer = nullptr;
static strobe_plan_t gPlan;
static strobe_state_t gStrobe;
static bool gRunning = false;

static bool IRAM_ATTR onAlarm(gptimer_handle_t timer,
                              const gptimer_alarm_event_data_t *, void *) {
  int led, level;
  uint64_t next = strobe_step(&gStrobe, &gPlan, &led, &level);
  gpio_set_level(led ? LED2_PIN : LED1_PIN, level);
  gptimer_alarm_config_t alarm = {};
  alarm.alarm_count = next;
  gptimer_set_alarm_action(timer, &alarm);
  return false;
}

static void strobeStart(double hz) {
  if (gRunning) { gptimer_stop(gTimer); gRunning = false; }
  gpio_set_level(LED1_PIN, 0);
  gpio_set_level(LED2_PIN, 0);
  gPlan = strobe_plan(hz, FLASH_DUTY * 1e6 / hz, 0);
  gStrobe.base_q16 = (uint64_t)100 << 16;
  gStrobe.state = 0;
  gptimer_set_raw_count(gTimer, 0);
  gptimer_alarm_config_t alarm = {};
  alarm.alarm_count = gStrobe.base_q16 >> 16;
  gptimer_set_alarm_action(gTimer, &alarm);
  gptimer_start(gTimer);
  gRunning = true;
}

static void strobeInit() {
  for (gpio_num_t p : {LED1_PIN, LED2_PIN}) {
    gpio_reset_pin(p);
    gpio_set_direction(p, GPIO_MODE_OUTPUT);
    gpio_set_drive_capability(p, GPIO_DRIVE_CAP_3);
    gpio_set_level(p, 0);
  }
  gptimer_config_t cfg = {};
  cfg.clk_src = GPTIMER_CLK_SRC_DEFAULT;
  cfg.direction = GPTIMER_COUNT_UP;
  cfg.resolution_hz = 1000000;   // 1 tick = 1 us
  ESP_ERROR_CHECK(gptimer_new_timer(&cfg, &gTimer));
  gptimer_event_callbacks_t cbs = {};
  cbs.on_alarm = onAlarm;
  ESP_ERROR_CHECK(gptimer_register_event_callbacks(gTimer, &cbs, nullptr));
  ESP_ERROR_CHECK(gptimer_enable(gTimer));
}

// ---- HD44780 LCD, 4-bit mode, write only (RW on GND) --------------------------------
static void lcdNibble(uint8_t n) {
  for (int i = 0; i < 4; i++) digitalWrite(LCD_D[i], (n >> i) & 1);
  digitalWrite(LCD_E, HIGH);
  delayMicroseconds(1);
  digitalWrite(LCD_E, LOW);
  delayMicroseconds(50);          // most commands need 37 us
}

static void lcdSend(uint8_t b, bool data) {
  digitalWrite(LCD_RS, data);
  lcdNibble(b >> 4);
  lcdNibble(b & 0x0F);
}

static void lcdCmd(uint8_t c) {
  lcdSend(c, false);
  if (c <= 0x03) delay(2);        // clear and home are slow
}

static void lcdInit() {
  pinMode(LCD_RS, OUTPUT);
  pinMode(LCD_E, OUTPUT);
  for (int p : LCD_D) pinMode(p, OUTPUT);
  digitalWrite(LCD_E, LOW);
  delay(50);                      // power-up time
  digitalWrite(LCD_RS, LOW);
  lcdNibble(0x3); delay(5);       // reset sequence into 4-bit mode
  lcdNibble(0x3); delayMicroseconds(150);
  lcdNibble(0x3);
  lcdNibble(0x2);
  lcdCmd(0x28);                   // 4-bit, 2 lines, 5x8 font
  lcdCmd(0x0C);                   // display on, no cursor
  lcdCmd(0x06);                   // move right after each character
  lcdCmd(0x01);                   // clear
}

static void lcdLine(int row, const char *text) {
  lcdCmd(0x80 | (row ? 0x40 : 0x00));
  int i = 0;
  for (; text[i] && i < 16; i++) lcdSend(text[i], true);
  for (; i < 16; i++) lcdSend(' ', true);
}

// ---- Note selection ------------------------------------------------------------------
static void showNote() {
  const Note &n = NOTES[noteIdx];
  double hz = noteHz(n.midi);
  strobeStart(hz);
  char l1[17], l2[17];
  snprintf(l1, sizeof l1, "%-3s  String %d", n.name, n.string);
  snprintf(l2, sizeof l2, "%8.3f Hz  %d/%d", hz, noteIdx + 1, NOTE_COUNT);
  lcdLine(0, l1);
  lcdLine(1, l2);
  Serial.printf("%s  string %d  %.3f Hz  flash %.0f us  (%d/%d)\n", n.name, n.string, hz,
                gPlan.flash_q16 / 65536.0, noteIdx + 1, NOTE_COUNT);
}

static void stepNote(int dir) {
  noteIdx = ((noteIdx + dir) % NOTE_COUNT + NOTE_COUNT) % NOTE_COUNT;   // wraps around
  showNote();
}

static void pollButton() {
  static bool down = false;
  static uint32_t lastEdge = 0;
  bool pressed = digitalRead(BTN_PIN) == LOW || digitalRead(BOOT_BTN) == LOW;
  uint32_t now = millis();
  if (pressed != down && now - lastEdge > 30) {   // debounce
    lastEdge = now;
    down = pressed;
    if (down) stepNote(1);
  }
}

static void pollSerial() {
  static String line;
  while (Serial.available()) {
    char c = Serial.read();
    if (c != '\n' && c != '\r') { if (line.length() < 16) line += c; continue; }
    line.trim();
    line.toLowerCase();
    if (line == "next") stepNote(1);
    else if (line == "prev") stepNote(-1);
    else if (line.length()) Serial.println("?  try: next, prev");
    line = "";
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(BTN_PIN, INPUT_PULLUP);
  pinMode(BOOT_BTN, INPUT_PULLUP);
  strobeInit();
  lcdInit();
  showNote();
}

void loop() {
  pollButton();
  pollSerial();
  delay(2);
}
