using System;
using System.Collections.Generic;
using System.Linq;
using Chassis.Api;
using Il2CppInterop.Runtime.InteropTypes.Arrays;
using Il2CppScheduleOne.Dialogue;
using Il2CppScheduleOne.NPCs.CharacterClasses;
using Il2CppScheduleOne.Vehicles;
using Il2CppScheduleOne.Vehicles.Modification;
using S1API.Vehicles;
using UnityEngine;
using UnityEngine.Localization;
using UnityEngine.Localization.Settings;
using LandVehicle = Il2CppScheduleOne.Vehicles.LandVehicle;
using VehicleColor = Il2CppScheduleOne.Vehicles.VehicleColor;
using Object = UnityEngine.Object;

namespace RX7FD
{
    /// <summary>The vehicle type: a Shitbox underneath, the RX-7 on top, with two seats instead of four.</summary>
    internal static class CarType
    {
        internal const string DriftPart = "rx7fd_drift", DriftSlot = "rx7fd_mode", DriftKey = "part." + DriftSlot;
        /// <summary>The stock car, and ver. 2 with the wide-body kit. Saves name a car by its code, so these must never change.</summary>
        private const string Stock = "rx7_fd", Kit = "rx7_fd_v2";
        internal static readonly string[] Codes = { Stock, Kit };
        private static string NameOf(string code) => code == Kit ? "RX-7 FD ver. 2" : "RX-7 FD";
        internal static bool Is(LandVehicle v) => v != null && Codes.Contains(v.VehicleCode);
        /// <summary>Ver. 2: fixed headlights, a wing of its own, wider wheels.</summary>
        internal static bool IsWide(LandVehicle v) => v.VehicleCode == Kit;
        /// <summary>The mode as this machine shows it, which for a borrowed car is the driver's own choice.</summary>
        internal static bool Drifts(LandVehicle v) => ChassisApi.ShownTuning(v, DriftKey) == DriftPart;
        private const float Top = 100f;
        private static float PriceOf(string code) => code == Kit ? 38000f : 30000f;
        /// <summary>The Shitbox's own, which this car inherits.</summary>
        internal const int TrunkSlots = 5;
        /// <summary>Height of the road below the Shitbox's root, from its wheels: -0.221 - 0.0675 - 0.3375.</summary>
        private const float Ground = -0.626f;
        /// <summary>The model's middle lies this far ahead of the wheels' middle.</summary>
        private const float Middle = -0.09f;

        /// <summary>How far a pop-up has turned when it is this much up, 0 to 1; the model file has them folded.</summary>
        internal static Quaternion Raised(float up) => Quaternion.Euler(-Core.RaiseAngle * up, 0f, 0f);

        internal static void Register()
        {
            foreach (string code in Codes)
            {
                VehicleRegistry.RegisterType(new VehicleTypeDefinition { Code = code, BaseCode = "shitbox", Name = NameOf(code), Price = PriceOf(code), TopSpeed = Top, OnBuild = root => Dress(root, code) });
                ChassisApi.SetPaintTargets(code, v => PaintSlots(v.transform, CarModel.Of(v)));
            }
            VehicleRegistry.OnTypesRegistered += NameIt;

            ChassisApi.RegisterTuningPart(new TuningPart
            {
                Id = DriftPart, Slot = DriftSlot, Label = "Drift Mode", Stats = new TuningStats { Torque = 1.15f, Steer = 1.45f },
                Fits = Codes.ToDictionary(c => c, _ => new PartFit()),
            });
            Gears.Register();
        }

        private static void Dress(GameObject root, string code)
        {
            bool wide = code == Kit;
            var file = wide ? CarModel.Wide : CarModel.File;
            var v = root.GetComponent<LandVehicle>();
            var lights = root.GetComponent<VehicleLights>();
            var old = root.transform.Find("Shitbox");
            Material paint = v.Color.BodyMeshes[0].Renderer.sharedMaterials[v.Color.BodyMeshes[0].MaterialIndex];
            foreach (var g in root.GetComponentsInChildren<LODGroup>(true)) Object.DestroyImmediate(g);
            foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true)) r.enabled = false;

            var model = new GameObject(CarModel.Root) { layer = root.layer };
            model.transform.SetParent(root.transform, false);
            model.transform.localPosition = new Vector3(0f, Ground, 0f);
            // Chassis takes the first LOD group it finds for the body, and the wheels have their own.
            model.transform.SetAsFirstSibling();
            var node = CarModel.Build(file, model.transform, root.layer, paint);
            EngineSound.Mute(root);

            Wheels(v, node);
            Lamps(lights, node, wide);
            Colliders(root, old, wide);

            v.Storage.StorageEntityName = "Trunk";
            // What lies in the trunk shows while it is open: onto this car's boot floor, which is a little higher and narrower.
            var shelf = old.Find("TrunkGrid");
            shelf.localPosition = new Vector3(0.531f, Ground + 0.635f, 1.80f);
            shelf.localScale = new Vector3(0.85f, 1f, 1f);

            var slots = PaintSlots(root.transform, file);
            var meshes = new Il2CppReferenceArray<VehicleColor.BodyMesh>(slots.Count);
            for (int i = 0; i < slots.Count; i++) meshes[i] = new VehicleColor.BodyMesh { Renderer = slots[i].Renderer.Cast<MeshRenderer>(), MaterialIndex = slots[i].MaterialIndex };
            // The Bodyshop paints through Chassis. The game's own colour would show whenever that paint comes off, and the
            // Shitbox's is a dull red.
            v.Color.BodyMeshes = Core.HasShop ? new Il2CppReferenceArray<VehicleColor.BodyMesh>(0) : meshes;
            v.Color.DefaultColor = EVehicleColor.White;

            // Rear-wheel drive. Every stock car has a drag of 0.2, which holds even the fastest below 70 on the speedometer;
            // this one is slipperier instead of brutally strong, so it glides.
            v._driveWheels = v._handbrakeWheels;
            v.motorTorque = new AnimationCurve(new Il2CppStructArray<Keyframe>(new[] { new Keyframe(0f, 370f), new Keyframe(45f, 345f), new Keyframe(100f, 265f), new Keyframe(125f, 0f) }));
            v.maxSteeringAngle = DriftMath.StockLock;
            // The Shitbox has the weakest brakes of all cars (0.6, the Coupe 1.1), and the game fades them below the top speed.
            v.BrakeForceMultiplier = 1.45f;
            v.handBrakeForce = 2000f;
            v.Rb.mass = 1100f;
            v.Rb.drag = 0.12f;
            v.Rb.angularDrag = 0.3f;
            v.centerOfMass.localPosition = new Vector3(0f, -0.30f, 0.02f);

            foreach (var ps in root.GetComponentsInChildren<ParticleSystem>(true))
                if (ps.gameObject.name == "SmokeParticles") ps.transform.position = root.transform.TransformPoint(wide ? 0.47f : 0.55f, Ground + (wide ? 0.24f : 0.29f), wide ? -2.50f : -2.42f);

            Lods(model, node);
            // Bare until Car looks up what this one has.
            foreach (var n in node)
                if (n.Key is "spoiler_1" or "lip_1" or "bay" or "hood_under") n.Value.gameObject.SetActive(false);
            ChassisApi.Register(Profile(code, v, model.transform, node));
            Core.Log.Msg(NameOf(code) + " built: " + node.Count + " parts.");
        }

        private static void Wheels(LandVehicle v, Dictionary<string, Transform> node)
        {
            foreach (var w in v.GetComponentsInChildren<Wheel>(true))
            {
                Vector3 at = v.transform.InverseTransformPoint(w.transform.position);
                var mine = node["wheel_" + (at.z > 0f ? "f" : "r") + (at.x < 0f ? "l" : "r")];
                float radius = mine.localPosition.y;
                var wc = w.wheelCollider;
                float scale = w.transform.lossyScale.y;
                wc.radius = radius / scale;
                // The Shitbox's springs carry 1200 kg; softer ones ride over kerbs and expansion joints more calmly.
                var spring = wc.suspensionSpring;
                spring.spring = 40000f; spring.damper = 5000f;
                wc.suspensionSpring = spring;
                // The wheel hangs this far below its mount when the car stands (see Wheel.ApplyDefaultWheelModelPosition).
                float hang = wc.suspensionDistance * (1f - wc.suspensionSpring.targetPosition) * scale;
                w.transform.position = mine.position + v.transform.up * hang;
                w.DriftParticles.transform.position = mine.position - v.transform.up * radius;
                w.wheelModel.localPosition = new Vector3(0f, -hang / scale, 0f);
                mine.SetParent(w.wheelModel, true);
                mine.localPosition = Vector3.zero;
                mine.rotation = v.transform.rotation;
                // The old tyre keeps its collider for the parked car.
                w.staticCollider.transform.localScale = Vector3.Scale(w.staticCollider.transform.localScale, Vector3.one * (radius / 0.3375f));
            }
        }

        private static void Lamps(VehicleLights l, Dictionary<string, Transform> node, bool wide)
        {
            l.headLightMeshes = Renderers(node, "lamp_head_l", "lamp_head_r");
            l.brakeLightMeshes = Renderers(node, "lamp_brake");
            l.reverseLightMeshes = Renderers(node, "lamp_reverse");
            // Lit lamps keep the game's glowing materials; unlit ones look like the model's own glass.
            l.headLightMat_Off = CarModel.Mat("lens");
            l.brakeLightMat_Off = CarModel.Mat("red");
            l.reverseLightMat_Off = CarModel.Mat("lens");
            // The beams point ahead when the pop-ups are up, so that is how they are fitted.
            var folded = new[] { node["popup_l"].localRotation, node["popup_r"].localRotation };
            if (!wide) { node["popup_l"].localRotation = folded[0] * Raised(1f); node["popup_r"].localRotation = folded[1] * Raised(1f); }
            for (int i = 0; i < l.headLightSources.Length && i < 2; i++)
            {
                var t = l.headLightSources[i].transform;
                t.SetParent(node[i == 0 ? "lamp_head_l" : "lamp_head_r"], true);
                t.position = Center(l.headLightMeshes[i], out _) + l.transform.forward * (wide ? 0.25f : 0.05f);
            }
            node["popup_l"].localRotation = folded[0]; node["popup_r"].localRotation = folded[1];
            Spread(l.brakeLightSources, l.brakeLightMeshes[0]);
            Spread(l.reverseLightSources, l.reverseLightMeshes[0]);
        }

        /// <summary>Puts the two lights of a lamp pair at the ends of the one mesh that shows both.</summary>
        private static void Spread(Il2CppReferenceArray<Light> lights, MeshRenderer mesh)
        {
            var at = Center(mesh, out var half);
            for (int i = 0; i < lights.Length; i++)
                lights[i].transform.position = at + mesh.transform.TransformVector((i % 2 == 0 ? -0.8f : 0.8f) * half.x, 0f, -half.z - 0.1f);
        }

        /// <summary>The template is inactive, and Renderer.bounds is wrong on inactive objects; the mesh's own bounds are not.</summary>
        private static Vector3 Center(MeshRenderer r, out Vector3 half)
        {
            var b = r.GetComponent<MeshFilter>().sharedMesh.bounds;
            half = b.extents;
            return r.transform.TransformPoint(b.center);
        }

        private static Il2CppReferenceArray<MeshRenderer> Renderers(Dictionary<string, Transform> node, params string[] names)
            => new(names.Select(n => node[n].GetComponent<MeshRenderer>()).ToArray());

        /// <summary>The Shitbox's own colliders, stretched from its 4.0 x 1.77 m to the model's 4.7 x 1.94 m, or 2.04 m with the kit.</summary>
        private static void Colliders(GameObject root, Transform old, bool wide)
        {
            float more = wide ? 1.05f : 1f;
            foreach (string name in new[] { "Main Collider", "Roof Collider" })
            {
                var t = old.Find(name);
                // Turned a quarter about x, so the mesh's own y is the car's length.
                t.localScale = Vector3.Scale(t.localScale, new Vector3(1.10f * more, 1.175f, 0.97f));
                t.position += root.transform.forward * Middle;
            }
            var box = root.transform.Find("BoundingBox");
            box.localScale = new Vector3(1.98f * more, 1.42f, 4.74f);
            box.localPosition = new Vector3(0f, Ground + 0.71f, Middle);
        }

        private static void Lods(GameObject model, Dictionary<string, Transform> node)
        {
            // Chassis and the Bodyshop swap and colour wheels through a group of their own on each wheel, like the game's cars have.
            // A wheel is a seventh of the car, so it reaches the same distances at a seventh of the screen height.
            var wheels = new[] { "wheel_", "rim_" };
            foreach (string w in new[] { "fl", "fr", "rl", "rr" })
                Group(node["wheel_" + w].gameObject, node.Where(n => wheels.Any(p => n.Key.StartsWith(p + w))), 1f / 7f);
            Group(model, node.Where(n => !wheels.Any(p => n.Key.StartsWith(p + "f") || n.Key.StartsWith(p + "r"))), 1f);
        }

        private static void Group(GameObject on, IEnumerable<KeyValuePair<string, Transform>> parts, float size)
        {
            var node = parts.ToDictionary(n => n.Key, n => n.Value);
            var levels = new List<Renderer>[] { new(), new(), new() };
            foreach (var n in node)
            {
                var r = n.Value.GetComponent<MeshRenderer>();
                if (r == null) continue;
                int at = n.Key.IndexOf('@');
                if (at >= 0) { levels[n.Key[at + 1] - '0'].Add(r); continue; }
                // A part without a simpler version shows at every distance (lamps); others hand over to theirs.
                levels[0].Add(r);
                // The open hood keeps its inside and its rod: the paint alone is gone when you look at it from the front.
                // Nobody can read the gauges, or see the gear lever and small engine parts, from a distance.
                if (n.Key.StartsWith("needle") || n.Key is "dash_ends" or "ignition_key" or "gear_stick" or "glovebox_lid" or "belt" or "belt_ac" || n.Key.StartsWith("pulley") || n.Key.StartsWith("fan_")) continue;
                if (!node.ContainsKey(n.Key + "@1")) levels[1].Add(r);
                if (!node.ContainsKey(n.Key + "@2")) levels[2].Add(r);
            }
            var heights = new[] { 0.18f, 0.06f, 0.008f };
            var lods = new Il2CppReferenceArray<LOD>(3);
            for (int i = 0; i < 3; i++) lods[i] = new LOD { screenRelativeTransitionHeight = heights[i] * size, renderers = new Il2CppReferenceArray<Renderer>(levels[i].ToArray()) };
            var group = on.AddComponent<LODGroup>();
            group.SetLODs(lods);
            group.RecalculateBounds();
        }

        private static ChassisProfile Profile(string code, LandVehicle v, Transform model, Dictionary<string, Transform> node)
        {
            var p = new ChassisProfile { Code = code, Frame = CarModel.Root, Lamps = new LampProfile() };
            // Without names Chassis still handles the switch and leaves the lamps to this mod.
            if (!Signals.Own) { p.Lamps.Left.Add("lamp_ind_l"); p.Lamps.Right.Add("lamp_ind_r"); }
            // The model's wheel lies flat in its pivot, so the column is the up axis; Chassis expects forward otherwise.
            // It turns the hands with the wheel up to 90 degrees; past that they let go and the arms cross.
            p.Steering = new SteeringProfile { Path = "steering", Axis = Vector3.up, Ratio = 2.5f, Max = 70f };
            // Only the mirrors' live glass; cabin and windows are the model's own.
            p.Interior = new InteriorProfile { Lining = false, Glass = null, Parts = { Mirrors.Plate(0), Mirrors.Plate(1) } };
            p.Parts.Add(new PartProfile { Name = Bay.Lid, Path = "hood", Angle = Bay.HoodAngle, Seconds = 1.1f, Sign = -1f });
            // The ignition lock, Chassis's own. The key stands between off and on in the model file and turns clockwise about the lock.
            p.Controls.Add(new ControlProfile
            {
                Name = Ignition.Key, Label = "Ignition", Kind = "toggle", Path = "ignition_lock", Action = Ignition.Key, Source = Ignition.Key,
                Axis = Ignition.Axis, Angle = 0.04f, BoxCenter = Ignition.Axis * 0.02f, BoxSize = Vector3.one * 0.05f,
            });
            // Chassis wants this second switch too. The car has no such button, so it sits on a lamp nobody reaches from inside, and does not move.
            p.Controls.Add(new ControlProfile { Name = Ignition.Auto, Kind = "toggle", Path = "lamp_reverse", Action = Ignition.Auto, Source = Ignition.Auto, Angle = 0f });
            // Chassis's own glovebox: it swings the lid, opens the slots, and saves and shares what is inside.
            p.Controls.Add(new ControlProfile { Name = "glovebox", Label = "Glovebox", Kind = "button", Path = "glovebox_lid", Action = "glovebox", Axis = Vector3.forward, Press = 0.004f });
            // Two seats: the game takes its number of places from this list.
            v.Seats = new Il2CppReferenceArray<VehicleSeat>(new[] { v.Seats[0], v.Seats[1] });
            for (int i = 0; i < v.Seats.Length; i++)
            {
                var at = node["seat_" + i].localPosition;
                v.Seats[i].transform.position = model.TransformPoint(at);
                var seat = ChassisApi.FitSeat(v, i, model, i == 0 ? node["steering"] : null);
                Fit(seat, at);
                p.Seats.Add(seat);
            }
            return p;
        }

        /// <summary>
        /// FitSeat is made for cars whose floor lies lower, so the feet go onto this one's. The roof is low too: leaning back with the
        /// seat and sinking into it keeps hair and hats inside. The eyes are where the head then is. All tried in game.
        /// </summary>
        private static void Fit(SeatProfile seat, Vector3 at)
        {
            seat.Recline = 17f;
            seat.Root += new Vector3(0f, -0.06f, 0f);
            seat.Eyes = at + new Vector3(0f, 0.92f, -0.09f);
            seat.Feet.Position = at + new Vector3(0.12f, 0.17f, 0.74f);
            seat.Feet.Knee = at + new Vector3(0.18f, 0.72f, 0.41f);
        }

        /// <summary>The slots that take the body colour.</summary>
        private static List<PaintTarget> PaintSlots(Transform car, CarFile file)
        {
            var list = new List<PaintTarget>();
            foreach (var r in car.GetComponentsInChildren<MeshRenderer>(true))
            {
                var n = file.Find(r.gameObject.name);
                if (n == null) continue;
                for (int i = 0; i < n.Subs.Count; i++)
                    if (n.Subs[i].Mat == "paint") list.Add(new PaintTarget(r, i, false));
            }
            return list;
        }

        private static Locale _named;

        /// <summary>
        /// The game reads the name through a getter that native code inlines, so a patch on it can stay silent. An
        /// entry in the game's own text table works everywhere: dealer, map and menus.
        /// </summary>
        private static void NameIt()
        {
            try
            {
                _named = LocalizationSettings.SelectedLocale;
                foreach (var p in Il2CppScheduleOne.DevUtilities.NetworkSingleton<VehicleManager>.Instance.VehiclePrefabs)
                {
                    if (!Is(p)) continue;
                    var donor = Il2CppScheduleOne.DevUtilities.NetworkSingleton<VehicleManager>.Instance.GetVehiclePrefab("shitbox");
                    var table = donor._localizedName.TableReference;
                    var strings = LocalizationSettings.StringDatabase.GetTable(table);
                    if (strings.GetEntry(p.VehicleCode) == null) strings.AddEntry(p.VehicleCode, NameOf(p.VehicleCode));
                    p._localizedName = new LocalizedString { TableReference = table, TableEntryReference = p.VehicleCode };
                }
            }
            catch (Exception e) { Core.Log.Error("The car keeps the Shitbox's name: " + e); }
        }

        /// <summary>Every language has a text table of its own, so the name goes into the new one when the player changes it.</summary>
        internal static void KeepName() { if (LocalizationSettings.SelectedLocale != _named) NameIt(); }

        /// <summary>Puts both cars on Jeremy's list. True once they are there.</summary>
        internal static bool ListAtDealer()
        {
            var talk = Object.FindObjectOfType<DialogueHandler_VehicleSalesman>(true);
            if (talk == null || talk.Salesman == null) return false;
            foreach (string code in Codes)
            {
                bool there = false;
                foreach (var l in talk.Salesman.Listings) there |= l.vehicleCode == code;
                if (!there) talk.Salesman.Listings.Add(new Jeremy.DealershipListing { vehicleCode = code });
            }
            Core.Log.Msg("Jeremy sells the RX-7 FD now.");
            return true;
        }
    }
}
