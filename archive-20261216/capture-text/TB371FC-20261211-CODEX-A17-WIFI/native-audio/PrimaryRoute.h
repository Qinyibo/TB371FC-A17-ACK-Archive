// SPDX-License-Identifier: Apache-2.0
#pragma once

namespace tb371fc::audio {

// Owned by one primary PCM stream and used by its worker thread.
class PrimaryRoute {
  public:
    explicit PrimaryRoute(bool input) : input_(input) {}
    ~PrimaryRoute();

    PrimaryRoute(const PrimaryRoute&) = delete;
    PrimaryRoute& operator=(const PrimaryRoute&) = delete;

    int start(int card, int device);
    int stop();

  private:
    const bool input_;
    bool active_ = false;
};

}  // namespace tb371fc::audio
