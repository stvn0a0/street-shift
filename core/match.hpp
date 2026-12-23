// How far did this patch of ground move between two photos?
#pragma once

#include <array>
#include <cstddef>
#include <span>

namespace street {

inline constexpr int WINDOW = 128;                 // pixels, 77 m
inline constexpr int SEARCH = 20;                  // pixels each way
inline constexpr int SIDE = 2 * SEARCH + 1;        // 41
inline constexpr int NEAR = 3;                     // a rival peak must be further than this from the best one
inline constexpr int FINE = 10;                    // steps per pixel when refining
inline constexpr std::size_t CUT = WINDOW + 2;     // one extra pixel all round, to see the edges
using Patch = std::span<const float, CUT * CUT>;

struct Match {
    float east, south;                             // pixels
    float ratio;                                   // best score over the best score elsewhere; 0 = blank, nothing measured
    std::array<float, SIDE * SIDE> score;          // scores around the best shift, best = 1
};

Match match_patch(Patch a, Patch b);

}  // namespace street
