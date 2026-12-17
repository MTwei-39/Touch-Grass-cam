#include <Arduino_RouterBridge.h>
#include <Arduino_LED_Matrix.h>
#include "Garden.h"

Garden garden;
Arduino_LED_Matrix matrix;
int shown = -1;

// Python calls these methods using Bridge.call.
int gardenInit(int saved, int goal, int grace, int decay) {
  return garden.begin(saved, goal, grace, decay, millis()) ? garden.snapshot() : -1;
}
int gardenReport(int posture) {
  return garden.report(posture, millis()) ? garden.snapshot() : -1;
}
int gardenSnapshot() {
  garden.advance(millis());
  return garden.snapshot();
}

void drawStage(int stage) {
  uint8_t frame[8][13] = {};
  if (stage == 8) {
    const char *gift[] = {"0000110110000", "0000101010000", "0011111111100",
                          "0010001000100", "0011111111100", "0001001001000",
                          "0001001001000", "0001111111000"};
    for (int y=0;y<8;++y)
      for (int x=0;x<13;++x) frame[y][x] = gift[y][x] == '1';
  } else {
    for (int x=0;x<13;++x) frame[7][x] = 1;
    frame[6][6] = 1;
    for (int x=0;x<13;x+=2) {
      int height = stage - (x == 6 ? 0 : 1 + x%3);
      for (int y=0;y<height;++y) frame[6-y][x] = 1;
    }
  }
  matrix.renderBitmap(frame, 8, 13);
}

void setup() {
  matrix.begin();
  Bridge.begin();
  Bridge.provide_safe("garden_init", gardenInit);
  Bridge.provide_safe("garden_report", gardenReport);
  Bridge.provide_safe("garden_snapshot", gardenSnapshot);
}

void loop() {
  garden.advance(millis());
  int stage = garden.stage();
  if (shown != stage) {
    shown = stage;
    drawStage(stage);
  }
  delay(10);
}
