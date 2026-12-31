using System;

namespace RX7FD
{
    /// <summary>How far the needles turn from zero, in degrees: the dials drawn by tools/cabin.py. No Unity types.</summary>
    internal static class Gauges
    {
        internal const float SpeedSweep = 270f, SpeedLast = 180f, RevsSweep = 270f, RevsLast = 9000f;

        internal static float Speed(float kmh) => SpeedSweep * Math.Clamp(kmh / SpeedLast, 0f, 1.02f);
        internal static float Revs(float rpm) => RevsSweep * Math.Clamp(rpm / RevsLast, 0f, 1.02f);
    }
}
