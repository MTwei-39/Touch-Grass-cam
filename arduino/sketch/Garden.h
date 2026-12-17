#pragma once
#include <stdint.h>

// No Arduino-specific calls here so you can test the rules with a desktop C++ compiler.
class Garden {
 public:
  enum Posture { Unknown=0, Sitting=1, Standing=2, Away=3 };
  enum Phase { Paused=0, Growing=1, StandingStill=2, Resting=3, Withering=4, Gift=5 };
  static constexpr uint32_t HEARTBEAT_MS = 2500;

  bool begin(int saved, int goal, int grace, int decay, uint32_t now) {
    if (goal < 1000 || goal > 86400000 || saved < 0 || saved > goal ||
        grace < 0 || grace > 86400000 || decay < 0 || decay > 60) return false;
    total_ = saved;
    goal_ = goal;
    grace_ = grace;
    decay_ = decay;
    previous_ = now;
    away_ = lease_ = 0;
    posture_ = Unknown;
    ready_ = true;
    return true;
  }

  bool ready() const { return ready_; }

  void advance(uint32_t now) {
    if (!ready_) return;
    const uint32_t elapsed = now - previous_; // handles millis() wrap
    previous_ = now;
    const uint32_t dt = elapsed < lease_ ? elapsed : lease_;
    lease_ -= dt;
    if (total_ < goal_) {
      if (posture_ == Sitting) {
        total_ += int(dt);
        if (total_ > goal_) total_ = goal_;
      } else if (posture_ == Away) {
        // Only the interval after the grace period loses EXP.
        const uint32_t free = away_ < uint32_t(grace_) ? uint32_t(grace_) - away_ : 0;
        const uint32_t penalty = dt > free ? dt-free : 0;
        const uint32_t add = dt < free ? dt : free;
        away_ += add; // saturate at grace, even after days away
        total_ -= int(penalty) * decay_;
        if (total_ < 0) total_ = 0;
      }
    }
    if (!lease_) {
      posture_ = Unknown;
      away_ = 0;
    }
  }

  bool report(int posture, uint32_t now) {
    if (!ready_ || posture < Unknown || posture > Away) return false;
    advance(now);
    if (posture != Away) away_ = 0;
    posture_ = posture;
    lease_ = HEARTBEAT_MS;
    return true;
  }

  int total() const { return total_; }
  int stage() const { return ready_ ? int((int64_t(total_) * 8) / goal_) : 0; }
  int phase() const {
    if (!ready_) return Paused;
    if (total_ >= goal_) return Gift;
    if (posture_ == Sitting) return Growing;
    if (posture_ == Standing) return StandingStill;
    if (posture_ == Away) return away_ >= uint32_t(grace_) && decay_ ? Withering : Resting;
    return Paused;
  }
  // Encode milliseconds and a 3-bit phase in a single 32-bit RPC response.
  int snapshot() const { return ready_ ? total_*8 + phase() : -1; }

 private:
  bool ready_ = false;
  int posture_ = Unknown, total_ = 0, goal_ = 86400000, grace_ = 0, decay_ = 0;
  uint32_t previous_ = 0, lease_ = 0, away_ = 0;
};
