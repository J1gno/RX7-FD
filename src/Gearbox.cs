using System;

namespace RX7FD
{
    /// <summary>The revs the engine would turn: the RX-7's own five gears, shifted by speed and throttle. Sound only, for
    /// a car no player drives and a Chassis without gears; otherwise see Gears. No Unity types.</summary>
    internal static class Gearbox
    {
        internal const float Idle = 750f, Limit = 8000f;
        /// <summary>The speeds of the recorded loops, assets/engine_*.pcm.</summary>
        internal static readonly int[] Loops = { 750, 1500, 2300, 3600, 5300, 6100, 7200 };
        internal static readonly float[] Ratios = { 3.483f, 2.015f, 1.391f, 1f, 0.719f };
        /// <summary>The real car has 4.1; the game's roads are too short for gears that long.</summary>
        private const float Final = 5.2f, Tyre = 1.98f;

        internal static float Rpm(int gear, float kmh) => kmh / 3.6f / Tyre * 60f * Ratios[gear] * Final;

        /// <summary>Easy driving shifts early, full throttle runs out every gear. The gap between up and down keeps it from hunting.</summary>
        internal static int Shift(int gear, float kmh, float load)
        {
            if (gear < Ratios.Length - 1 && Rpm(gear, kmh) > 4200f + 3500f * load) return gear + 1;
            if (gear > 0 && Rpm(gear, kmh) < 1700f + 1900f * load) return gear - 1;
            return gear;
        }

        /// <summary>What the engine turns: the wheels' share, or more while the clutch slips when pulling away.</summary>
        internal static float Target(int gear, float kmh, float load)
            => Math.Clamp(Math.Max(Rpm(gear, kmh), Idle + 2100f * load), Idle, Limit);

        // The game plays its own engines at 0.05 to 0.1. This one is meant to be heard: 9 dB above them idling and 13 dB flat out.
        internal const float Relay = 0.5f, Stop = 0.5f, Start = 2.5f;
        internal static float Loudness(float rpm, float load) => 0.40f + 0.14f * load + 0.17f * rpm / Limit;

        /// <summary>How much faster a loop has to run for its bangs to fall on those of the louder one, so that both sound like one engine.
        /// A rotary bangs twice a turn, and every loop but the idle starts on a bang. Too small a change of pitch to hear.</summary>
        internal static float CatchUp(float time, int loop, float leadTime, int lead)
        {
            float behind = (leadTime * lead - time * loop) / 30f;
            behind -= MathF.Round(behind);
            return 1f + Math.Clamp(behind * 0.12f, -0.03f, 0.03f);
        }

        /// <summary>How loud loop <paramref name="i"/> is at these revs: two neighbours cross over, everything else is silent.</summary>
        internal static float Share(int i, float rpm)
        {
            float at = Loops[i];
            if (rpm <= at) { if (i == 0) return 1f; float low = Loops[i - 1]; return rpm <= low ? 0f : MathF.Sin((rpm - low) / (at - low) * MathF.PI / 2f); }
            if (i == Loops.Length - 1) return 1f;
            float high = Loops[i + 1];
            return rpm >= high ? 0f : MathF.Cos((rpm - at) / (high - at) * MathF.PI / 2f);
        }
    }
}
