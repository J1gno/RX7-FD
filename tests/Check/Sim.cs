using System;
using RX7FD;

/// <summary>
/// The car from above, with the game's own numbers: the Shitbox's tyre curves (slip 0.4 and 0.5, values 1 and 0.75, stiffness
/// 2), drag per kilogram, gearing 5. Good enough to compare settings, not to replace a test drive.
/// </summary>
sealed class Sim
{
    const float Dt = 0.02f, Radius = 0.357f, Half = DriftMath.WheelBase / 2f;
    public static readonly (float At, float Torque)[] Curve = { (0f, 370f), (45f, 345f), (100f, 265f), (125f, 0f) };
    public float Drag = 0.12f, Mass = 1100f, Torque = 1f, Gearing = 1f, Full = DriftMath.StockLock, Grip = 1f, Brakes = 1f;
    public bool Drift;
    public float V, Side, Yaw, Angle, Slip, Metres, Time, Heading;
    float _rate, _grip = 1f, _last;

    public float Shown => V * 3.6f * 1.4f;

    float Pull(float kmh)
    {
        kmh /= Gearing;
        for (int i = 1; i < Curve.Length; i++)
            if (kmh < Curve[i].At) {
                // Unity's keys have flat tangents, so the curve eases between them.
                float t = (kmh - Curve[i - 1].At) / (Curve[i].At - Curve[i - 1].At);
                return Torque * (Curve[i - 1].Torque + (Curve[i].Torque - Curve[i - 1].Torque) * t * t * (3f - 2f * t));
            }
        return 0f;
    }

    static float Tyre(float lateral, float along, float load, float grip)
    {
        float s = MathF.Abs(lateral) / MathF.Max(MathF.Abs(along), 1f), x = MathF.Min(s / 0.4f, 1f);
        float mu = s <= 0.4f ? x * (1.5f - 0.5f * x * x) : s >= 0.5f ? 0.75f : 1f - (s - 0.4f) * 2.5f;
        return -MathF.Sign(lateral) * mu * 2f * grip * load;
    }

    /// <summary>Metres to stop from a speed on the display, with the game's brake curve: 0.6 when slow, 1 at the top speed.</summary>
    public static float Stop(float shown, float factor, float topSpeed)
    {
        float v = shown / 1.4f / 3.6f, m = 0f;
        for (; v > 0.5f; m += v * Dt) v -= MathF.Min(4f * factor * (0.6f + 0.4f * MathF.Min(v * 3.6f / topSpeed, 1f)) / Radius, 2f * 9.81f) * Dt;
        return m;
    }

    public void Step(float throttle, float steer, bool handbrake = false)
    {
        float kmh = MathF.Sqrt(V * V + Side * Side) * 3.6f;
        float most = DriftMath.Lock(V * 3.6f, Full, Drift ? Slip : 0f, steer);
        Angle += Math.Clamp(steer * most - Angle, -DriftMath.Rate(most) * Dt, DriftMath.Rate(most) * Dt);
        float a = Angle * MathF.PI / 180f, load = Mass * 9.81f / 2f + V * 3.6f * 2f;
        float gas = Drift && handbrake ? 1f : throttle;
        float want = Drift ? DriftMath.RearGrip(gas, most > 0f ? Angle / most : 0f, handbrake) : 1f;
        _grip += Math.Clamp(want - _grip, -1.5f * Dt, 1.5f * Dt);
        float front = Side + Yaw * Half, rear = Side - Yaw * Half;
        float along = V * MathF.Cos(a) + front * MathF.Sin(a), across = front * MathF.Cos(a) - V * MathF.Sin(a);
        float ff = Tyre(across, along, load, Grip * (handbrake ? 0.7f : 1f)), fr = Tyre(rear, V, load, Grip * _grip * (handbrake ? 0.3f : 1f));
        float push = handbrake ? -MathF.Sign(V) * MathF.Min((Drift ? DriftMath.DriftHandbrake : 2000f * Brakes) * 2f / Radius, 2f * load * 0.9f) : throttle * Pull(V * 3.6f) * 5f / Radius;
        float slipRate = (Slip - _last) / Dt; _last = Slip; _rate += (slipRate - _rate) * 0.2f;
        float assist = handbrake && !Drift ? 0f : DriftMath.Hold(Drift, Slip, _rate, most > 0f ? Angle / most : 0f, gas, kmh);
        float ax = (push - ff * MathF.Sin(a)) / Mass - Drag * V + Yaw * Side, ay = (ff * MathF.Cos(a) + fr) / Mass - Drag * Side - Yaw * V;
        float carry = Drift ? DriftMath.Carry(Slip, throttle, kmh) / MathF.Max(kmh / 3.6f, 1f) : 0f;
        ax += carry * V; ay += carry * Side;
        Yaw += ((ff * MathF.Cos(a) - fr) * Half / (Mass * 2.03f) + assist - 0.3f * Yaw) * Dt;
        V += ax * Dt; Side += ay * Dt; Heading += Yaw * Dt; Metres += V * Dt; Time += Dt;
        Slip = kmh > 3f ? DriftMath.Slip(Side, V) : 0f;
    }
}
