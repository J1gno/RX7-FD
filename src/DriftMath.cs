using System;

namespace RX7FD
{
    /// <summary>The numbers behind steering and sliding. No Unity types, so tests can drive a simulated car with them.</summary>
    internal static class DriftMath
    {
        /// <summary>Metres between the axles, and the steering angle of the car without upgrades.</summary>
        internal const float WheelBase = 2.67f, StockLock = 32f;
        internal const float MaxAssist = 5f;

        /// <summary>
        /// The largest useful wheel angle, in degrees: all of it when parking, at speed only what the tyres can turn into
        /// a corner. In a slide, steering against it may always reach the direction the car travels in, and steering further
        /// into it turns the wheels less: they would only plough.
        /// </summary>
        internal static float Lock(float kmh, float full, float slip, float steer)
        {
            float v = MathF.Max(kmh, 1f) / 3.6f;
            float turn = MathF.Atan(WheelBase * 11f / (v * v)) * 180f / MathF.PI * full / StockLock;
            if (slip * steer > 0f) turn += MathF.Abs(slip);
            else turn *= MathF.Max(0.25f, 1f - MathF.Abs(slip) / 35f);
            return MathF.Min(full, turn);
        }

        /// <summary>Degrees per second that reach this lock in a fifth of a second, so a tap is as gentle at speed as in town.</summary>
        internal static float Rate(float angle) => Math.Clamp(angle * 5f, 30f, 140f);

        /// <summary>
        /// What Chassis's speed steering leaves of the angle, to be divided out: it counts from the top speed, which suits
        /// the slow stock cars.
        /// </summary>
        internal static float ChassisShare(float kmh, float topSpeed) => 1f - 0.65f * Smooth(kmh / topSpeed);

        /// <summary>
        /// Sideways grip of the rear tyres in drift mode, least with throttle and steering together, as a factor on top of the game's own cut for the handbrake; that
        /// one leaves them loose, so the slide goes on when the lever is let go.
        /// </summary>
        internal static float RearGrip(float throttle, float steer, bool handbrake)
            => handbrake ? 0.6f : 0.75f - 0.30f * Math.Clamp(throttle * MathF.Abs(steer), 0f, 1f);

        /// <summary>
        /// Handbrake torque in drift mode: enough to unsettle the rear, whose grip the game cuts anyway. The full one, and
        /// brake upgrades raise it, stops the car before the slide has begun.
        /// </summary>
        internal const float DriftHandbrake = 300f;

        /// <summary>Degrees between where the car points and where it goes; positive when it slides to its right.</summary>
        internal static float Slip(float sideways, float forward) => MathF.Atan2(sideways, forward) * 180f / MathF.PI;

        /// <summary>
        /// Turning acceleration (rad/s²) that steadies a slide, like a damped spring on its angle. Drift mode holds the
        /// angle the driver asks for: wide with throttle while steering into the corner, straight again when the key is let go.
        /// Without drift mode it lets the car come back straight.
        /// </summary>
        internal static float Hold(bool drift, float slip, float slipRate, float steer, float throttle, float kmh)
        {
            // Throttle and steering start a slide in drift mode; before there is one, the key says which way.
            float ask = drift ? MathF.Min(MathF.Abs(steer), 1f) * Math.Clamp(throttle, 0f, 1f) : 0f;
            float weight = MathF.Max(Smooth((MathF.Abs(slip) - (drift ? 2f : 6f)) / 8f), ask) * Smooth((kmh - 6f) / 10f);
            if (weight <= 0f) return 0f;
            float side = MathF.Abs(slip) < 2f && ask > 0f ? -MathF.Sign(steer) : MathF.Sign(slip);
            float want = drift ? side * Math.Clamp(3f - steer * side * (throttle > 0.1f ? 30f : 12f), 0f, 34f) : 0f;
            float turn = (5.4f * slipRate - 9f * (want - slip)) * MathF.PI / 180f;
            return Math.Clamp(turn, -MaxAssist, MaxAssist) * weight;
        }

        /// <summary>
        /// Push along the way the car travels (m/s²), for the speed a slide with throttle would keep on real tyres. The
        /// game's grip sideways knows nothing of wheelspin, so without it every drift ends as if in sand.
        /// </summary>
        internal static float Carry(float slip, float throttle, float kmh)
            => 11f * MathF.Min(MathF.Sin(MathF.Min(MathF.Abs(slip), 90f) * MathF.PI / 180f), 0.6f) * Math.Clamp(throttle, 0f, 1f) * Smooth((MathF.Abs(slip) - 6f) / 8f) * Smooth((85f - kmh) / 40f) * Smooth((kmh - 6f) / 10f);

        private static float Smooth(float t) { t = Math.Clamp(t, 0f, 1f); return t * t * (3f - 2f * t); }
    }
}
