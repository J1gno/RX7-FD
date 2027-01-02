// Run from the project folder: dotnet run --project tests/Check
using System;
using System.IO;
using System.Linq;
using RX7FD;

int failed = 0;
void Ok(bool ok, string what) { if (!ok) failed++; Console.WriteLine((ok ? "ok    " : "FAIL  ") + what); }

Ok(DriftMath.RearGrip(1f, 1f, false) < DriftMath.RearGrip(0f, 1f, false) && DriftMath.RearGrip(1f, 0f, false) == DriftMath.RearGrip(0f, 0f, false), "throttle loosens the rear, but only while steering");
Ok(DriftMath.RearGrip(9f, 1f, false) >= 0.44f, "rear grip has a floor");
Ok(DriftMath.Lock(0f, 32f, 0f, 1f) == 32f && DriftMath.Lock(60f, 32f, 0f, 1f) < 8f, "full lock to park, a little at speed");
Ok(DriftMath.Lock(60f, 46f, 30f, 1f) > 30f && DriftMath.Lock(60f, 46f, 30f, -1f) < 12f, "only steering against the slide gets the big angle");
Ok(DriftMath.Hold(true, 3f, 0f, 0f, 1f, 60f) == 0f && DriftMath.Hold(true, 40f, 0f, 0f, 1f, 5f) == 0f, "no help when straight or slow");
Ok(MathF.Abs(DriftMath.Hold(true, 170f, 900f, 0f, 1f, 60f)) <= DriftMath.MaxAssist, "help is limited");

// How the car drives, in the simulator.
string cs = File.ReadAllText("src/CarType.cs");
var car0 = CarFile.Read(File.OpenRead("assets/rx7.bin"));
Ok(Sim.Curve.All(k => cs.Contains($"new Keyframe({k.At}f, {k.Torque}f)")) && cs.Contains("drag = 0.12f") && cs.Contains("mass = 1100f"), "the simulator has the car's own torque and drag");
(float Seconds, float Metres, float Top) Run(float torque, float gearing, float mass)
{
    var c = new Sim { Torque = torque, Gearing = gearing, Mass = 1100f * mass }; float at = 0f, m = 0f;
    while (c.Time < 90f) { c.Step(1f, 0f); if (at == 0f && c.Shown >= 100f) { at = c.Time; m = c.Metres; } }
    return (at, m, c.Shown);
}
var stock = Run(1f, 1f, 1f); var full = Run(1.35f * 1.15f, 1.3f, 0.8f);
Console.WriteLine($"stock: 100 after {stock.Seconds:F1} s and {stock.Metres:F0} m, top {stock.Top:F0}; every upgrade: {full.Seconds:F1} s, {full.Metres:F0} m, top {full.Top:F0}");
Ok(stock.Seconds is > 3f and < 7f && stock.Metres < 120f, "the stock car is quicker than an AE86, which needs over 9 s");
Ok(stock.Top is > 135f and < 155f && full.Top > stock.Top + 20f && full.Top < 205f && full.Seconds > 2f, "upgrades are worth it and stay sane");
// Each performance upgrade alone, with the factors Chassis and the Bodyshop give it.
float before = stock.Seconds;
foreach (float torque in new[] { 1.10f, 1.20f, 1.35f }) { var r = Run(torque, 1f, 1f); Ok(r.Seconds < before && r.Top > stock.Top, $"engine x{torque:F2}: 100 after {r.Seconds:F1} s, top {r.Top:F0}"); before = r.Seconds; }
{ var r = Run(1.15f, 1f, 1f); Ok(r.Seconds < stock.Seconds && r.Top > stock.Top, $"turbo: 100 after {r.Seconds:F1} s, top {r.Top:F0}"); }
before = stock.Top;
foreach (float gearing in new[] { 1.1f, 1.2f, 1.3f }) { var r = Run(1f, gearing, 1f); Ok(r.Top > before, $"transmission x{gearing:F1}: 100 after {r.Seconds:F1} s, top {r.Top:F0}"); before = r.Top; }
before = stock.Seconds;
foreach (float mass in new[] { 0.9f, 0.8f }) { var r = Run(1f, 1f, mass); Ok(r.Seconds < before, $"weight x{mass:F1}: 100 after {r.Seconds:F1} s, top {r.Top:F0}"); before = r.Seconds; }
foreach (float steer in new[] { 1.15f, 1.3f }) Ok(DriftMath.Lock(60f, 32f * steer, 0f, 1f) > DriftMath.Lock(60f, 32f, 0f, 1f) * (steer - 0.02f), $"steering x{steer:F2} turns tighter at speed too");
Ok(!car0.Nodes.Any(n => new[] { "engine", "turbo", "gearbox", "carbon", "skirts", "nitro", "caliper", "band", "disc", "wheel_trim" }.Any(n.Name.StartsWith)), "no upgrade changes the look of the car");
foreach (float kmh in new[] { 25f, 45f, 65f })
{
    var c = new Sim { V = kmh / 3.6f }; float over = 0f, slide = 0f, settled = 0f;
    for (int i = 0; i < 100; i++) { c.Step(0.4f, 1f); over = MathF.Max(over, c.Yaw); slide = MathF.Max(slide, MathF.Abs(c.Slip)); }
    settled = c.Yaw; float g = c.Yaw * c.V / 9.81f; int back = 0;
    while (back < 100 && MathF.Abs(c.Yaw) > 0.05f) { c.Step(0.4f, 0f); back++; }
    Console.WriteLine($"casual {kmh} km/h: {g:F2} g, slide {slide:F1} deg, overshoot {over / settled - 1f:P0}, straight again after {back * 0.02f:F2} s");
    Ok(slide < 12f && over < settled * 1.25f && back < 50, $"casual at {kmh} km/h turns in and out without a wobble");
}
// The stock car, and one with every upgrade the way a player really has it.
foreach (var (what, torque, gearing, mass, steering, brakes) in new[] { ("stock", 1f, 1f, 1f, 1f, 1f), ("tuned", 1.35f, 1.3f, 0.9f, 1.3f, 1.6f) })
    foreach (float kmh in new[] { 30f, 40f, 50f, 70f })
        foreach (bool pull in new[] { true, false })
        {
            var c = new Sim { V = kmh / 3.6f, Drift = true, Full = 32f * 1.45f * steering, Torque = torque * 1.15f, Gearing = gearing, Mass = 1100f * mass, Brakes = brakes };
            float begun = 0f;
            for (int i = 0; i < 100; i++) { c.Step(1f, 1f, pull && i < 20); if (begun == 0f && -c.Slip > 15f) begun = c.Time; }
            float lo = 99f, hi = 0f, most = 0f, slow = 999f;
            for (int i = 0; i < 150; i++) { c.Step(1f, 0.0f + (i % 50 < 25 ? 1f : 0f)); lo = MathF.Min(lo, -c.Slip); hi = MathF.Max(hi, -c.Slip); slow = MathF.Min(slow, c.V * 3.6f); }
            for (int i = 0; i < 60; i++) { c.Step(0.5f, -c.Slip > 6f ? -1f : 0f); most = MathF.Max(most, c.Slip); }
            Console.WriteLine($"drift {what} {kmh} km/h{(pull ? " handbrake" : "")}: slides after {begun:F2} s, angle {lo:F0} to {hi:F0} deg, slowest {slow:F0} km/h, after {most:F0} the other way, {c.Slip:F0} at the end");
            // The stock engine is too weak to keep a slide going after a handbrake pull this slow; it only has to stay tame.
            Ok(begun is > 0f and < 1f && lo > 8f && (slow > 18f || what == "stock" && pull && kmh < 35f) && hi < 55f, $"{what}: starts and holds a drift from {kmh} km/h{(pull ? " with the handbrake" : "")}");
            Ok(most < 14f && MathF.Abs(c.Slip) < 8f, "and comes out of it straight");
        }
{ var c = new Sim { V = 14f, Drift = true, Full = 46f }; for (int i = 0; i < 300; i++) c.Step(0f, 1f, true); Console.WriteLine($"handbrake alone in drift mode, from 50 km/h: {c.V * 3.6f:F0} km/h after 6 s"); Ok(c.V < 3f, "the handbrake alone stops a drifting car"); }
Ok(DriftMath.Hold(false, 0f, 0f, 1f, 1f, 60f) == 0f, "casual mode never starts a slide");

// Brakes: the game's factor for the Shitbox was 0.6; the Coupe, the best stock car, has 1.1 and a top speed of 60.
float brake = 1.45f, before100 = Sim.Stop(100f, 0.6f, 100f), last = Sim.Stop(100f, brake, 100f);
Console.WriteLine($"stops from 100 on the display: before {before100:F0} m, now {last:F0} m, Coupe {Sim.Stop(100f, 1.1f, 60f):F0} m");
Ok(cs.Contains("BrakeForceMultiplier = 1.45f") && cs.Contains("handBrakeForce = 2000f") && last < before100 * 0.6f, "brakes far better than before");
foreach (float factor in new[] { 1.2f, 1.4f, 1.6f }) { float m = Sim.Stop(100f, brake * factor, 100f); Ok(m < last, $"brake upgrade x{factor:F1}: {m:F0} m"); last = m; }

Ok(!Lamps.Blinks(0f) && !Lamps.Blinks(0.1f) && Lamps.Blinks(0.2f) && !Lamps.Blinks(0.6f) && Lamps.Blinks(0.9f), "the indicators wait for the relay, then flash");

Ok(cs.Contains("StorageEntityName = \"Trunk\""), "the trunk is called Trunk");

foreach (float load in new[] { 0f, 0.5f, 1f })
{
    int gear = 0, shifts = 0; float top = 0f;
    for (float kmh = 0f; kmh <= 201f; kmh += 0.25f)
    {
        int next = Gearbox.Shift(gear, kmh, load);
        if (next != gear) { shifts++; Ok(next == gear + 1 && Gearbox.Shift(next, kmh, load) == next, $"load {load}: gear {gear + 1} to {next + 1} at {kmh} km/h and stays there"); }
        gear = next; top = MathF.Max(top, Gearbox.Target(gear, kmh, load));
    }
    Ok(shifts == gear && top <= Gearbox.Limit, $"load {load}: never hunts between gears, {top:F0} rpm at most");
}
Ok(Gearbox.Target(0, 0f, 0f) == Gearbox.Idle, "stands at idle");
for (float rpm = Gearbox.Idle; rpm <= Gearbox.Limit; rpm += 50f)
{
    float power = 0f; for (int i = 0; i < Gearbox.Loops.Length; i++) power += Gearbox.Share(i, rpm) * Gearbox.Share(i, rpm);
    if (MathF.Abs(power - 1f) > 0.001f) Ok(false, $"engine loops leave a hole at {rpm} rpm");
}
foreach (string n in Gearbox.Loops.Select(l => "engine_" + l).Concat(new[] { "start", "stop", "tick", "tock" }))
{
    var b = File.Exists($"assets/{n}.pcm") ? File.ReadAllBytes($"assets/{n}.pcm") : Array.Empty<byte>();
    Ok(b.Length > 1000 && b.Length % 2 == 0, $"has the sound {n}");
    if (!n.StartsWith("engine_") || b.Length == 0) continue;
    int At(int i) => BitConverter.ToInt16(b, i * 2);
    int most = 0; for (int i = 1; i < b.Length / 2; i++) most = Math.Max(most, Math.Abs(At(i) - At(i - 1)));
    Ok(Math.Abs(At(0) - At(b.Length / 2 - 1)) <= most, $"{n} loops without a click");
}

// "wide" checks ver. 2, whose file holds only what differs from the first car.
bool wide = args.Contains("wide");
var car = wide ? CarFile.Read(File.OpenRead("assets/rx7_wide.bin"), car0) : car0;
if (wide)
{
    // At the rear wheels, below the mirrors.
    float Half(CarFile f, string n) { var v = f.Find(n).Verts; return Enumerable.Range(0, v.Length / 3).Where(i => v[i * 3 + 1] < 0.9f && v[i * 3 + 2] < 0.5f).Max(i => MathF.Abs(v[i * 3])); }
    int shared = car.Nodes.Count(car0.Nodes.Contains); string type = File.ReadAllText("src/CarType.cs");
    Ok(car.Nodes.Count == car0.Nodes.Count && shared > 40, $"ver. 2 shares {shared} of {car.Nodes.Count} parts with the first car");
    Ok(Half(car, "body") - Half(car0, "body") is > 0.03f and < 0.06f, $"its flares stand {(Half(car, "body") - Half(car0, "body")) * 1000f:F0} mm out on each side");
    foreach (string w in new[] { "fl", "fr", "rl", "rr" }) Ok(MathF.Abs(car.Find("wheel_" + w).Pos[0]) - MathF.Abs(car0.Find("wheel_" + w).Pos[0]) is > 0.02f and < 0.05f && car.Find("wheel_" + w).Pos[1] == car0.Find("wheel_" + w).Pos[1], "wheel " + w + " stands further out, at the same height");
    float tyre = car.Find("wheel_rr").Pos[0] + Half(car, "wheel_rr");
    Ok(tyre < Half(car, "body") + 0.005f, $"the rear tyres end {(Half(car, "body") - tyre) * 1000f:F0} mm inside the flares");
    foreach (string n in new[] { "interior", "bay", "motor", "steering", "gear_stick", "hatch" }) Ok(ReferenceEquals(car.Find(n), car0.Find(n)), n + " is the first car's own");
    Ok(File.ReadAllText("src/Cars.cs").Contains("new Mirrors(v.transform, model, CarModel.Of(v))"), "each car's live mirrors take the shape of its own glass");
    // The muffler's burnt tip, and the smoke that CarType puts behind it.
    var b = car.Find("body"); var tip_ = b.Subs.Single(x => x.Mat == "burnt").Tris.Distinct().ToArray(); float Mid(int axis) => (tip_.Max(i => b.Verts[i * 3 + axis]) + tip_.Min(i => b.Verts[i * 3 + axis])) / 2f;
    var puff = System.Text.RegularExpressions.Regex.Match(type, @"TransformPoint\(wide \? ([\d.]+)f.*?Ground \+ \(wide \? ([\d.]+)f.*?wide \? (-[\d.]+)f");
    Ok(MathF.Abs(float.Parse(puff.Groups[1].Value) - Mid(0)) < 0.01f && MathF.Abs(float.Parse(puff.Groups[2].Value) - Mid(1)) < 0.02f && tip_.Min(i => b.Verts[i * 3 + 2]) - float.Parse(puff.Groups[3].Value) is > 0.02f and < 0.12f, $"the smoke leaves the one muffler, {Mid(0) * 100f:F0} cm right of the middle");
    Ok(type.Contains("Stock = \"rx7_fd\"") && type.Contains("Kit = \"rx7_fd_v2\"") && type.Contains("\"RX-7 FD ver. 2\""), "both cars keep their codes, and the dealer shows ver. 2 by its name");
}
foreach (string n in new[] { "body", "popup_l", "popup_r", "lamp_head_l", "lamp_head_r", "lamp_brake", "lamp_reverse", "lamp_ind_l", "lamp_ind_r",
    "wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr", "steering", "hood_paint", "spoiler_1", "lip_1", "lid_l", "lid_r", "hatch", "hatch_lining", "seat_0", "seat_1", "gear_stick", "glovebox_lid", "body@1", "body@2", "interior@2" })
    Ok(car.Find(n) != null, "has " + n);
Ok(car.Nodes.All(n => n.Subs.All(s => s.Tris.Length % 3 == 0 && s.Tris.All(i => i >= 0 && i < n.Verts.Length / 3))), "every triangle points at real vertices");
Ok(car.Nodes.All(n => n.Verts.All(float.IsFinite) && n.Normals.All(float.IsFinite)), "no broken numbers");
Ok(car.Nodes.All(n => n.Subs.All(s => car.Mats.Any(m => m.Name == s.Mat))), "every material exists");
Ok(car.Mats.All(m => m.Texture == "" || car.Textures.ContainsKey(m.Texture)), "every texture exists");
foreach (string p in new[] { "popup_l", "popup_r" })
    Ok(car.Nodes.Any(n => n.Name.StartsWith("lamp_head") && n.Parent >= 0 && car.Nodes[n.Parent].Name == p), p + " carries its lamp");
Ok(car.Find("wheel_fl")?.Pos[0] < 0 && car.Find("wheel_fr")?.Pos[0] > 0 && car.Find("wheel_fl")?.Pos[2] > car.Find("wheel_rl")?.Pos[2], "left is left and front is front");
foreach (string w in new[] { "fl", "fr", "rl", "rr" })
{
    int at = car.Nodes.IndexOf(car.Find("wheel_" + w));
    Ok(car.Find("rim_" + w)?.Parent == at, "wheel " + w + " carries its rim");
}
var rimAt = car.Find("steering").Verts; float Size(int a) => rimAt.Where((_, i) => i % 3 == a).Max() - rimAt.Where((_, i) => i % 3 == a).Min();
Ok(MathF.Abs(Size(0) - Size(2)) < 0.01f && Size(1) < Size(0) * 0.7f && cs.Contains("Path = \"steering\", Axis = Vector3.up"), "the steering wheel turns about its column");
var white = car.Mats.First(m => m.Name == "paint");
Ok(white.R > 0.9f && white.B > 0.9f, "a new car is white");
Ok(car.Find("seat_2") == null && cs.Contains("new[] { v.Seats[0], v.Seats[1] }"), "it has two seats");
foreach (string p in new[] { "hood", "bay", "lip_1", "hatch", "popup_l", "popup_r" })
    Ok(car.Find(p)?.Parent == -1, p + " sits directly under the car, where the mod looks for it");
foreach (string l in new[] { "lamp_head_l", "lamp_head_r", "lamp_brake", "lamp_reverse", "lamp_ind_l", "lamp_ind_r" })
    Ok(car.Find(l)?.Subs.Count == 1, l + " has the one material the game swaps");
foreach (string m in new[] { "lens", "red", "amber", "atlas", "rim", "paint", "glass" }) Ok(car.Mats.Any(x => x.Name == m), "has material " + m);
Ok(System.Text.RegularExpressions.Regex.Match(File.ReadAllText("tools/prepare.py"), @"RAISE = (\d+)").Groups[1].Value
    == System.Text.RegularExpressions.Regex.Match(File.ReadAllText("src/Core.cs"), @"RaiseAngle = (\d+)").Groups[1].Value, "model and mod fold the pop-ups by the same angle");
// The hood and what is under it.
{
    string bayCs = File.ReadAllText("src/Bay.cs"); float opens = float.Parse(System.Text.RegularExpressions.Regex.Match(bayCs, @"HoodAngle = (\d+)f").Groups[1].Value);
    Ok(System.Text.RegularExpressions.Regex.Match(File.ReadAllText("tools/prepare.py"), @"OPEN = (\d+)").Groups[1].Value == opens.ToString("F0"), "model and mod open the hood by the same angle");
    foreach (var (part, on) in new[] { ("hood_paint", "hood"), ("hood_under", "hood"), ("hood_hook", "hood"), ("rod", "bay"), ("fan_l", "bay"), ("fan_r", "bay"), ("motor", "bay"), ("belt", "motor"), ("belt_ac", "motor"), ("pulley_ac", "motor"), ("pulley_water", "motor"), ("pulley_crank", "motor"), ("pulley_alt", "motor") })
        Ok(car.Find(part) is { } n && n.Parent >= 0 && car.Nodes[n.Parent].Name == on && n.Rot[3] == 1f, part + " hangs on the " + on);
    System.Numerics.Vector3 At(string n) => new(car.Find(n).Pos[0], car.Find(n).Pos[1], car.Find(n).Pos[2]);
    var up = System.Numerics.Quaternion.CreateFromAxisAngle(System.Numerics.Vector3.UnitX, -opens * MathF.PI / 180f);
    var tip = At("hood") + System.Numerics.Vector3.Transform(At("hood_hook"), up); float rodLong = car.Find("rod").Verts.Where((_, i) => i % 3 == 0).Max();
    Ok(MathF.Abs((tip - At("rod")).Length() - rodLong) < 0.003f, $"the {rodLong * 100:F0} cm prop rod reaches the open hood at {tip.Y:F2} m");
    var lid = car.Find("hood_paint"); float front = Enumerable.Range(0, lid.Verts.Length / 3).Max(i => System.Numerics.Vector3.Transform(new(lid.Verts[i * 3], lid.Verts[i * 3 + 1], lid.Verts[i * 3 + 2]), up).Y) + At("hood").Y;
    Ok(front is > 1.6f and < 2.1f, $"the open hood stands {front:F2} m high");
    // Closed, nothing pokes through: every point of the bay lies below the hood's skin above it.
    var skin = car.Find("hood_paint"); var hinge = At("hood"); float worst = 9f; string who = "";
    foreach (string part in new[] { "bay", "motor", "fan_l", "fan_r", "rod", "belt", "belt_ac", "pulley_alt" })
    {
        var n = car.Find(part); var at = At(part); for (int p = n.Parent; p >= 0; p = car.Nodes[p].Parent) at += new System.Numerics.Vector3(car.Nodes[p].Pos[0], car.Nodes[p].Pos[1], car.Nodes[p].Pos[2]);
        for (int i = 0; i < n.Verts.Length; i += 3)
        {
            float x = n.Verts[i] + at.X - hinge.X, y = n.Verts[i + 1] + at.Y - hinge.Y, z = n.Verts[i + 2] + at.Z - hinge.Z;
            foreach (var sub in skin.Subs)
                for (int t = 0; t < sub.Tris.Length; t += 3)
                {
                    int a = sub.Tris[t] * 3, b = sub.Tris[t + 1] * 3, c = sub.Tris[t + 2] * 3; float[] s = skin.Verts;
                    float d = (s[b + 2] - s[c + 2]) * (s[a] - s[c]) + (s[c] - s[b]) * (s[a + 2] - s[c + 2]); if (MathF.Abs(d) < 1e-9f) continue;
                    float u = ((s[b + 2] - s[c + 2]) * (x - s[c]) + (s[c] - s[b]) * (z - s[c + 2])) / d, w = ((s[c + 2] - s[a + 2]) * (x - s[c]) + (s[a] - s[c]) * (z - s[c + 2])) / d;
                    if (u < 0f || w < 0f || u + w > 1f) continue;
                    float gap = u * s[a + 1] + w * s[b + 1] + (1f - u - w) * s[c + 1] - y; if (gap < worst) { worst = gap; who = part; }
                }
        }
    }
    Ok(worst > 0f, $"nothing under the closed hood pokes through it; the closest, on the {who}, is {worst * 1000f:F0} mm below");
    int Tris(string n) => car.Find(n).Subs.Sum(s => s.Tris.Length / 3);
    int bay = new[] { "bay", "motor", "belt", "belt_ac", "fan_l", "fan_r", "pulley_water", "pulley_crank", "pulley_alt", "pulley_ac", "rod", "hood_under" }.Sum(Tris);
    // The paint has only an outside: without its inside the open hood is gone from the front, further away.
    string skip = File.ReadAllLines("src/CarType.cs").Single(l => l.Contains("\"gear_stick\"") && l.Contains("continue"));
    Ok(!skip.Contains("hood_under") && !skip.Contains("\"rod\""), "the open hood keeps its inside and its rod at every distance");
    Ok(bay < 60000 && Tris("bay@2") + Tris("motor@2") < 3000, bay + " triangles under the open hood, none while it is closed");
}
string dials = File.ReadAllText("tools/cabin.py");
Ok(dials.Contains($"sweep={Gauges.SpeedSweep:F0}, last={Gauges.SpeedLast:F0},") && dials.Contains($"sweep={Gauges.RevsSweep:F0}, last={Gauges.RevsLast / 1000f:F0},"), "needles and dials use the same scale");
Ok(Gauges.Speed(0f) == 0f && Gauges.Speed(90f) == 135f && Gauges.Revs(4500f) == 135f && Gauges.Speed(500f) < 280f, "needles point at the right numbers");
foreach (string n in new[] { "needle_speed", "needle_rpm" }) Ok(car.Find(n)?.Parent == -1 && car.Find(n).Rot.SequenceEqual(car.Find("needle_speed").Rot), n + " is there and lies on the dial");
// Where a needle's tip points from the hub after turning about its own up, as Unity does it: +x is the driver's right, +y up the dial.
System.Numerics.Vector3 Tip(string n, float degrees)
{
    var node = car.Find(n); var q = new System.Numerics.Quaternion(node.Rot[0], node.Rot[1], node.Rot[2], node.Rot[3]);
    var turn = System.Numerics.Quaternion.CreateFromAxisAngle(System.Numerics.Vector3.UnitY, degrees * MathF.PI / 180f);
    var tip = Enumerable.Range(0, node.Verts.Length / 3).Select(i => new System.Numerics.Vector3(node.Verts[i * 3], 0f, node.Verts[i * 3 + 2])).OrderByDescending(v => v.Length()).First();
    return System.Numerics.Vector3.Normalize(System.Numerics.Vector3.Transform(tip, q * turn));
}
foreach (var (n, mid, end) in new[] { ("needle_speed", Gauges.Speed(90f), Gauges.Speed(180f)), ("needle_rpm", Gauges.Revs(4500f), Gauges.Revs(9000f)) })
    Ok(Tip(n, 0f) is { X: < -0.6f, Y: < -0.3f } && Tip(n, mid) is { Y: > 0.9f } && Tip(n, end) is { X: > 0.6f, Y: < -0.3f }, n + " sweeps clockwise for the driver, from lower left over the top to lower right");
Ok(car.Mats.Where(m => m.Emission > 0f && m.Texture != "").Select(m => m.Name).OrderBy(n => n).SequenceEqual(new[] { "gauges" }), "only the gauges glow through their picture");
foreach (string p in new[] { "spoiler_1", "hatch_lining" }) Ok(car.Nodes[car.Find(p).Parent].Name == "hatch", p + " opens with the trunk");
Ok(car.Find("hatch").Pos[2] < -0.8f && car.Find("hatch").Verts.Where((_, i) => i % 3 == 2).Max() < 0.03f, "the hatch hangs on its front edge");
var gate = car.Find("hatch"); var swing = new System.Numerics.Quaternion(gate.Rot[0], gate.Rot[1], gate.Rot[2], gate.Rot[3])
    * System.Numerics.Quaternion.CreateFromAxisAngle(System.Numerics.Vector3.UnitX, float.Parse(System.Text.RegularExpressions.Regex.Match(File.ReadAllText("src/Cars.cs"), @"HatchAngle = (\d+)f").Groups[1].Value) * MathF.PI / 180f);
var open = Enumerable.Range(0, gate.Verts.Length / 3).Select(i => System.Numerics.Vector3.Transform(new(gate.Verts[i * 3], gate.Verts[i * 3 + 1], gate.Verts[i * 3 + 2]), swing)).ToArray();
Ok(open.Max(v => v.Y) > 0.6f && open.Min(v => v.Y) > -0.15f, $"the open hatch stands {gate.Pos[1] + open.Max(v => v.Y):F1} m high and clears the car");

// The lever Chassis moves: upright on the tunnel, its foot below the boot's top, left of the driver.
var stick = car.Find("gear_stick"); float knob = stick.Verts.Where((_, i) => i % 3 == 1).Max();
Ok(stick.Parent == -1 && stick.Rot[3] == 1f && stick.Subs.Count == 1 && MathF.Abs(stick.Pos[0]) < 0.01f && car.Find("seat_0").Pos[0] > 0.3f, "the gear lever stands in the middle, on the driver's left");
Ok(stick.Verts.Where((_, i) => i % 3 == 1).Min() is > -0.02f and < 0.01f && knob is > 0.15f and < 0.25f && stick.Pos[1] < 0.485f, $"it turns about its foot inside the boot, the knob {knob * 100:F0} cm above");
Ok(File.ReadAllText("src/Gears.cs").Contains("Path = \"gear_stick\""), "and the mod names it to Chassis");
{
    // Chassis turns the lid about its lower edge, and the hand reaches 1.25 m from the eyes: the lid hangs in front of the passenger, in reach of both seats.
    var box = car.Find("glovebox_lid"); float Lid(int a, bool most) { var all = box.Verts.Where((_, i) => i % 3 == a); return most ? all.Max() : all.Min(); }
    Ok(box.Pos[0] < -0.3f && Lid(0, true) - Lid(0, false) > 0.3f && Lid(1, true) - Lid(1, false) is > 0.06f and < 0.2f, "the glovebox is in front of the passenger");
    Ok(cs.Contains("Path = \"glovebox_lid\", Action = \"glovebox\"") && cs.Split('\n').Single(l => l.Contains("\"gear_stick\"") && l.Contains("continue")).Contains("\"glovebox_lid\""), "the mod names it to Chassis, and draws its lid up close only");
}

// The ignition key: a part of its own in both cabins, on the right of the column, standing out of the lock along the axis it turns about.
{
    string ign = File.ReadAllText("src/Ignition.cs"); var a = System.Text.RegularExpressions.Regex.Match(ign, @"Axis = new Vector3\((-?[\d.]+)f, (-?[\d.]+)f, (-?[\d.]+)f\)");
    var axis = System.Numerics.Vector3.Normalize(new(float.Parse(a.Groups[1].Value), float.Parse(a.Groups[2].Value), float.Parse(a.Groups[3].Value)));
    foreach (var cabinFile in new[] { car })
    {
        var key_ = cabinFile.Find("ignition_key"); var wheel = cabinFile.Find("steering"); float along = -9f, off = 0f;
        for (int i = 0; i < key_.Verts.Length; i += 3) { var p = new System.Numerics.Vector3(key_.Verts[i], key_.Verts[i + 1], key_.Verts[i + 2]); float d = System.Numerics.Vector3.Dot(p, axis); along = MathF.Max(along, d); off = MathF.Max(off, (p - axis * d).Length()); }
        Ok(key_.Parent == -1 && cabinFile.Find("ignition_lock").Pos.SequenceEqual(key_.Pos) && key_.Pos[0] - wheel.Pos[0] is > 0.1f and < 0.17f && along is > 0.04f and < 0.06f && off < 0.02f, $"the key is {(key_.Pos[0] - wheel.Pos[0]) * 100:F0} cm right of the wheel's middle and turns in the lock without wobbling");
    }
}

// Loudness beside the game's own cars, measured from its files: 0.022 idling and 0.035 flat out in the Shitbox.
float Rms(string n) { var b = File.ReadAllBytes($"assets/{n}.pcm"); double sum = 0; for (int i = 0; i < b.Length; i += 2) { double v = BitConverter.ToInt16(b, i) / 32768.0; sum += v * v; } return (float)Math.Sqrt(sum / (b.Length / 2)); }
float idling = Rms("engine_750") * Gearbox.Loudness(Gearbox.Idle, 0f), flat = Rms("engine_7200") * Gearbox.Loudness(Gearbox.Limit, 1f);
Console.WriteLine($"loudness: idling {idling:F3}, flat out {flat:F3}");
Ok(idling is > 0.05f and < 0.08f && flat is > 0.14f and < 0.20f, "the engine is clearly louder than the game's own and grows with the revs");

int cabin = car.Nodes.Where(n => n.Name is "interior" or "gear_stick" or "glovebox_lid" or "steering" or "needle_speed" or "needle_rpm").Sum(n => n.Subs.Sum(s => s.Tris.Length / 3));
Ok(cabin < 20000 && car.Find("interior").Subs.Count <= 2, cabin + " triangles in the cabin");

// Chassis's live picture covers each mirror face exactly: seen from its plate, the face reaches the picture's edges and lies flat behind the plate.
foreach (var m in Mirror.All)
{
    var face = car.Find(m.Face); float yaw = m.Yaw / 57.29578f, pitch = m.Pitch / 57.29578f;
    var fwd = new System.Numerics.Vector3(MathF.Sin(yaw) * MathF.Cos(pitch), -MathF.Sin(pitch), MathF.Cos(yaw) * MathF.Cos(pitch));
    var right = new System.Numerics.Vector3(MathF.Cos(yaw), 0f, -MathF.Sin(yaw)); var up = System.Numerics.Vector3.Cross(fwd, right);
    float x0 = 9f, x1 = -9f, y0 = 9f, y1 = -9f, z0 = 9f, z1 = -9f;
    for (int k = 0; k < face.Verts.Length; k += 3)
    {
        var p = new System.Numerics.Vector3(face.Verts[k] + face.Pos[0] - m.X, face.Verts[k + 1] + face.Pos[1] - m.Y, face.Verts[k + 2] + face.Pos[2] - m.Z);
        float x = System.Numerics.Vector3.Dot(p, right), y = System.Numerics.Vector3.Dot(p, up), z = System.Numerics.Vector3.Dot(p, fwd);
        x0 = MathF.Min(x0, x); x1 = MathF.Max(x1, x); y0 = MathF.Min(y0, y); y1 = MathF.Max(y1, y); z0 = MathF.Min(z0, z); z1 = MathF.Max(z1, z);
    }
    float w = (m.Width - 0.016f) / 2f, h = (m.Height - 0.016f) / 2f, off = new[] { MathF.Abs(x0 + w), MathF.Abs(x1 - w), MathF.Abs(y0 + h), MathF.Abs(y1 - h) }.Max();
    Ok(off < 0.002f && z1 - z0 < 0.007f && MathF.Abs(z0) < 0.004f, $"{m.Face}: the live picture ends within {off * 1000f:F1} mm of the mirror's edge");
}
// Two loops that start anywhere are in step within a third of a second.
foreach (var (loop, lead) in Gearbox.Loops.Skip(1).Zip(Gearbox.Loops.Skip(2)))
    foreach (float start in new[] { 0.001f, 0.004f, 0.011f, 0.017f })
    {
        float t = start, u = 0f, rpm = (loop + lead) / 2f, off = 1f;
        for (int k = 0; k < 20; k++) { t += rpm / loop * Gearbox.CatchUp(t, loop, u, lead) / 60f; u += rpm / lead / 60f; }
        off = (u * lead - t * loop) / 30f; off = MathF.Abs(off - MathF.Round(off));
        if (off > 0.12f) Ok(false, $"loop {loop} is still {off:F2} of a bang away from {lead} after a third of a second");
    }

int Count(System.Func<string, bool> which) => car.Nodes.Where(n => which(n.Name)).Sum(n => n.Subs.Sum(s => s.Tris.Length / 3));
bool Small(string n) => n.StartsWith("needle") || n is "ignition_key" or "gear_stick" or "glovebox_lid"; bool Under(string n) => n is "rod" or "belt" or "belt_ac" or "hood_under" || n.StartsWith("bay") || n.StartsWith("motor") || n.StartsWith("fan_") || n.StartsWith("pulley");
int close = Count(n => !n.Contains('@') && !Under(n)), afar = Count(n => !Under(n) && !Small(n) && (n.EndsWith("@2") || !n.Contains('@') && car.Find(n + "@2") == null));
Ok(close < (wide ? 64500 : 56000) && afar < (wide ? 9000 : 7500), $"{close} triangles up close with the hood shut, {afar} from afar");

var hub = car.Find("steering"); bool capped = false;
foreach (var s in hub.Subs) for (int i = 0; i < s.Tris.Length; i += 3)
{
    float Edge(int a, int b) { int p = s.Tris[i + a] * 3, q = s.Tris[i + b] * 3; return hub.Verts[p] * hub.Verts[q + 2] - hub.Verts[p + 2] * hub.Verts[q]; }
    float e0 = Edge(0, 1), e1 = Edge(1, 2), e2 = Edge(2, 0); capped |= e0 + e1 + e2 != 0f && (e0 >= 0f && e1 >= 0f && e2 >= 0f || e0 <= 0f && e1 <= 0f && e2 <= 0f);
}
Ok(capped, "nobody looks through the middle of the steering wheel");

// What the driver sees: seat.Eyes in src/CarType.cs. The gauges' picture stands between the wheel's hub and its rim, and the wheel sits on the dash.
{
    var e = System.Text.RegularExpressions.Regex.Match(cs, @"Eyes = at \+ new Vector3\(0f, ([\d.]+)f, (-?[\d.]+)f\)"); var seat = car.Find("seat_0").Pos;
    float eyeY = seat[1] + float.Parse(e.Groups[1].Value), eyeZ = seat[2] + float.Parse(e.Groups[2].Value);
    float Down(float y, float z) => MathF.Atan2(eyeY - y, z - eyeZ) * 57.29578f;
    var q = new System.Numerics.Quaternion(hub.Rot[0], hub.Rot[1], hub.Rot[2], hub.Rot[3]);
    var ring = Enumerable.Range(0, hub.Verts.Length / 3).Select(i => System.Numerics.Vector3.Transform(new(hub.Verts[i * 3], hub.Verts[i * 3 + 1], hub.Verts[i * 3 + 2]), q) + new System.Numerics.Vector3(hub.Pos[0], hub.Pos[1], hub.Pos[2])).Where(v => MathF.Abs(v.X - hub.Pos[0]) < 0.03f && v.Y > hub.Pos[1]).ToArray();
    float rimLow = ring.Where(v => v.Y > hub.Pos[1] + 0.12f).Max(v => Down(v.Y, v.Z)), hubTop = ring.Where(v => v.Y < hub.Pos[1] + 0.12f).Min(v => Down(v.Y, v.Z));
    var inside = car.Find("interior"); var seen = inside.Subs.Single(s => s.Mat == "gauges").Tris.Where(t => MathF.Abs(inside.Verts[t * 3] + inside.Pos[0] - hub.Pos[0]) < 0.25f)   // not the radio, whose display glows too
        .Select(t => Down(inside.Verts[t * 3 + 1] + inside.Pos[1], inside.Verts[t * 3 + 2] + inside.Pos[2])).ToArray();
    Ok(seen.Min() > rimLow - 1f && seen.Max() < hubTop + 2.5f, $"the driver sees the gauges, {seen.Min():F0} to {seen.Max():F0} degrees down, between the rim at {rimLow:F0} and the hub at {hubTop:F0}");
}

Console.WriteLine(failed == 0 ? "all good" : failed + " failed");
return failed == 0 ? 0 : 1;
