using System.Collections.Generic;
using System.Linq;
using Chassis.Api;
using Il2CppScheduleOne.Vehicles;
using UnityEngine;

namespace RX7FD
{
    /// <summary>
    /// Body options; without any the car is plain white. Each is a Chassis tuning key, so the host checks, syncs and saves it. Marco's performance upgrades
    /// change how the car drives and, on purpose, nothing about its looks.
    /// </summary>
    internal static class Options
    {
        internal const string Spoiler = "rx7fd.spoiler", Lip = "rx7fd.lip", Rim = "rims", Tint = "tint";

        /// <summary>The colour of ver. 2's rims, as on RE Amemiya's own red car.</summary>
        private static readonly Color Gold = new(0.50f, 0.40f, 0.25f);

        private static readonly string[] Keys = { Spoiler, Lip, Rim, Tint };

        internal static string Get(LandVehicle v, string key) => ChassisApi.ShownTuning(v, key) ?? "";

        /// <summary>Everything Apply shows, as one text, to notice a preview: Chassis raises no event for those.</summary>
        internal static string Shown(LandVehicle v) => string.Join("|", Keys.Select(k => Get(v, k)));

        /// <summary>Every mesh of the model on this car, by its name in the model file.</summary>
        internal static Dictionary<string, MeshRenderer> Meshes(LandVehicle v)
        {
            var all = new Dictionary<string, MeshRenderer>();
            foreach (var r in v.GetComponentsInChildren<MeshRenderer>(true)) if (CarModel.Of(v).Find(r.gameObject.name) != null) all[r.gameObject.name] = r;
            return all;
        }

        internal static void Apply(Dictionary<string, MeshRenderer> car, LandVehicle v)
        {
            void Show(string name, bool on) => car[name].gameObject.SetActive(on);

            bool wide = CarType.IsWide(v);
            Show("spoiler_1", Get(v, Spoiler) == "1");
            Show("lip_1", Get(v, Lip) == "1");

            // Rim colour and window tint are Chassis's own keys, but it only knows the near rims and the game's windows.
            foreach (var (mat, hex) in new[] { ("rim", Get(v, Rim).Split(',')[0]), ("glass", Get(v, Tint)) })
            {
                var own = CarModel.File.Mats.Find(m => m.Name == mat);
                var c = ColorUtility.TryParseHtmlString("#" + hex, out var got) ? got : wide && mat == "rim" ? Gold : new Color(own.R, own.G, own.B, own.A);
                foreach (var r in car.Values) Colour(CarModel.Of(v), r, mat, c);
            }
        }

        /// <summary>Shows every slot of one material on this mesh in another colour.</summary>
        private static void Colour(CarFile file, MeshRenderer r, string mat, Color c)
        {
            var subs = file.Find(r.gameObject.name).Subs;
            for (int i = 0; i < subs.Count; i++)
            {
                if (subs[i].Mat != mat) continue;
                var block = new MaterialPropertyBlock();
                block.SetColor("_BaseColor", c);
                r.SetPropertyBlock(block, i);
            }
        }
    }
}
