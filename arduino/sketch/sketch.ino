#include <Arduino_RouterBridge.h>
#include <Arduino_LED_Matrix.h>
#include "Garden.h"

Garden garden;
Arduino_LED_Matrix matrix;
constexpr uint32_t ANIMATION_INTERVAL_MS = 10000;
constexpr uint32_t BLINK_INTERVAL_MS = 500;
constexpr uint8_t ANIMATION_STEPS = 7;
uint32_t lastAnimationAt = 0;
uint8_t animationFrame = 0;
bool previewLit = true;
int shownStage = 0;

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
    // Each pixel is labeled with the step when it joins the tree. Zero stays dark.
    constexpr char tree[][14] = {
      "0000705070000",
      "0070654560700",
      "0766544456670",
      "0076543456700",
      "0007653567000",
      "0000062600000",
      "0000001000000",
    };
    const int growthStep = animationFrame + 1;
    for (int y = 0; y < 7; ++y) {
      for (int x = 0; x < 13; ++x) {
        const int pixelStep = tree[y][x] - '0';
        frame[y][x] = pixelStep > 0 && (pixelStep <= growthStep ||
                                        (previewLit && pixelStep == growthStep + 1));
      }
    }

    // The ground widens with earned progress, independently of the tree animation.
    for (int x = 6 - (stage + 1) / 2; x <= 6 + stage / 2; ++x) {
      frame[7][x] = 1;
    }
  }
  matrix.renderBitmap(frame, 8, 13);
}

void setup() {
  matrix.begin();
  lastAnimationAt = millis();
  drawStage(shownStage);
  Bridge.begin();
  Bridge.provide_safe("garden_init", gardenInit);
  Bridge.provide_safe("garden_report", gardenReport);
  Bridge.provide_safe("garden_snapshot", gardenSnapshot);
}

void loop() {
  const uint32_t now = millis();
  garden.advance(now);
  int stage = garden.stage();
  const uint32_t animationSteps = (now - lastAnimationAt) / ANIMATION_INTERVAL_MS;
  if (animationSteps) {
    lastAnimationAt += animationSteps * ANIMATION_INTERVAL_MS;
    animationFrame = (animationFrame + animationSteps) % ANIMATION_STEPS;
  }
  const bool nextPreviewLit = animationFrame + 1 < ANIMATION_STEPS &&
                              ((now - lastAnimationAt) / BLINK_INTERVAL_MS) % 2 == 0;
  const bool animationChanged = animationSteps || nextPreviewLit != previewLit;
  previewLit = nextPreviewLit;
  if (shownStage != stage || (stage < 8 && animationChanged)) {
    shownStage = stage;
    drawStage(stage);
  }
  delay(10);
}
