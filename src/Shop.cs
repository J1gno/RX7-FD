using System;
using System.Collections.Generic;
using System.Linq;
using Chassis.Api;
using HarmonyLib;
using Il2CppScheduleOne.Vehicles;
using MarcosBodyshop.Api;
using UnityEngine;

namespace RX7FD
{
    /// <summary>
    /// The RX-7's body parts, as sub-lists of the Bodyshop's own Lights &amp; Looks, only for this car.
    /// Only touch this class when the Bodyshop is installed: its types live there.
    /// </summary>
    internal static class Shop
    {
        private static readonly string[] TrunkParts = { "bodyshop_trunk_1", "bodyshop_trunk_2", "bodyshop_trunk_3" };
        private const string StockText = "Back to stock. Free, no refund.";

        internal static void Register()
        {
            Trunk();
            Join("looks", v => new[]
            {
                Part("Spoiler", "rx7fd_spoiler_none", "Stock", StockText, 0, Options.Spoiler, "", Rear),
                Part("Spoiler", "rx7fd_spoiler_wing", CarType.IsWide(v) ? "GT Wing" : "Wing", CarType.IsWide(v) ? "A carbon wing on two stays." : "A wing on two stands.", 1200, Options.Spoiler, "1", Rear),
                Part("Front Lip", "rx7fd_lip_none", "Stock", StockText, 0, Options.Lip, "", Front),
                Part("Front Lip", "rx7fd_lip_front", "Splitter", CarType.IsWide(v) ? "A carbon splitter with riveted skirts." : "A splitter under the bumper.", 400, Options.Lip, "1", Front),
            });
        }

        /// <summary>
        /// The Bodyshop offers bigger trunks only on the cars in its own list, so this one goes on it. The load the upgrade
        /// ties to the roof starts out hidden, to keep the car's look; the Bodyshop's own Roof Load switch shows it.
        /// </summary>
        private static void Trunk()
        {
            var stock = AccessTools.Field(typeof(BodyshopApi).Assembly.GetType("MarcosBodyshop.Builtin.Trunk"), "Stock")?.GetValue(null) as Dictionary<string, int>;
            var c = BodyshopApi.Category("trunk");
            if (stock == null || c == null) { Core.Log.Warning("Marco's Bodyshop changed its trunk upgrades; the RX-7 goes without them."); return; }
            foreach (string code in CarType.Codes) stock[code] = CarType.TrunkSlots;
            foreach (string id in TrunkParts) if (ChassisApi.TuningPartById(id) is { } p) foreach (string code in CarType.Codes) p.Fits[code] = new PartFit();
            var own = c.Entries;
            c.Entries = v => !CarType.Is(v) ? own(v) : own(v).Select(e =>
            {
                if (!TrunkParts.Contains(e.Id)) return e;
                var fit = e.Apply;
                e.Apply = x =>
                {
                    bool first = ChassisApi.InstalledPart(x, "trunk") == null;
                    string refused = fit(x);
                    if (refused == null && first) ChassisApi.SetTuning(x, "bodyshop.trunkload", "hidden");
                    return refused;
                };
                return e;
            });
        }

        /// <summary>Adds entries to one of the Bodyshop's own categories when an RX-7 is in the garage.</summary>
        private static void Join(string id, Func<LandVehicle, IEnumerable<BodyshopEntry>> mine)
        {
            var c = BodyshopApi.Category(id);
            if (c == null) { Core.Log.Warning("Marco's Bodyshop has no category '" + id + "'; the RX-7's own parts for it are missing."); return; }
            var own = c.Entries;
            c.Entries = v => CarType.Is(v) ? own(v).Concat(mine(v)) : own(v);
        }

        private static BodyshopEntry Part(string group, string id, string label, string text, int price, string key, string value, Func<LandVehicle, CameraShot?> camera)
            => new()
        {
            Id = id, Group = group, Label = label, Text = text, Price = price, Camera = camera,
            Installed = v => (ChassisApi.GetTuning(v, key) is null or "0" ? "" : ChassisApi.GetTuning(v, key)) == value,   // "0": a ver. 2 whose wing came off before it was sold on its own
            Preview = v => ChassisApi.PreviewTuning(v, key, value),
            EndPreview = v => ChassisApi.EndPreview(v, key),
            Apply = v => ChassisApi.SetTuning(v, key, value) ? null : "The garage could not fit it.",
        };

        // Points from the car's root, which sits 0.63 m above the road.
        private static CameraShot? Front(LandVehicle v) => CameraShot.Around(v, new Vector3(-2.4f, 0.95f, 4.9f), new Vector3(0f, 0f, 1.2f), 50f);
        private static CameraShot? Rear(LandVehicle v) => CameraShot.Around(v, new Vector3(-2.4f, 1.0f, -4.9f), new Vector3(0f, 0.2f, -1.2f), 50f);
    }
}
