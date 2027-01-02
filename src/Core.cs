using System;
using System.Linq;
using System.Runtime.CompilerServices;
using Chassis.Api;
using Il2CppScheduleOne;
using Il2CppScheduleOne.DevUtilities;
using Il2CppScheduleOne.UI;
using MelonLoader;
using UnityEngine;

[assembly: MelonInfo(typeof(RX7FD.Core), "RX-7 FD", "1.0.1", "J1gno")]
[assembly: MelonGame("TVGS", "Schedule I")]
[assembly: MelonAdditionalDependencies("Chassis", "S1API")]
[assembly: MelonOptionalDependencies("MarcosBodyshop", "ModManagerPlusCore", "DealerSubmenu")]
// ModManagerPlus reads these from the file, also while the mod is turned off.
[assembly: System.Reflection.AssemblyMetadata("MMP.Description", RX7FD.Manager.About)]
[assembly: System.Reflection.AssemblyMetadata("MMP.Icon", RX7FD.Manager.Icon)]

namespace RX7FD
{
    public sealed class Core : MelonMod
    {
        /// <summary>How far a pop-up turns between folded and raised, in degrees; RAISE in tools/prepare.py.</summary>
        internal const float RaiseAngle = 42f;

        internal static MelonLogger.Instance Log;
        /// <summary>Marco's Bodyshop is installed: the one place where the car is changed.</summary>
        internal static bool HasShop;
        /// <summary>Chassis's own speed steering, which it reads once at the start.</summary>
        internal static bool ChassisSteers = true;
        internal static MelonPreferences_Entry<KeyCode> DriftKey;

        public override void OnInitializeMelon()
        {
            Log = LoggerInstance;
            var prefs = MelonPreferences.CreateCategory("RX7FD", "RX-7 FD");
            DriftKey = prefs.CreateEntry("DriftKey", KeyCode.B, "Drift mode key");

            CarModel.Load();
            Signals.Install(HarmonyInstance);
            Ignition.Install(HarmonyInstance);
            CarType.Register();
            ChassisApi.TuningChanged += (v, _) => Cars.Refresh(v);
            ChassisApi.AddKeyHint("rx7fd.drift", "Drift Mode", c => Drives(c) && !CarType.Drifts(c.Vehicle), () => DriftKey.Value);
            ChassisApi.AddKeyHint("rx7fd.casual", "Casual Mode", c => Drives(c) && CarType.Drifts(c.Vehicle), () => DriftKey.Value);
            ChassisSteers = MelonPreferences.GetCategory("Chassis")?.GetEntry<bool>("SpeedSteering")?.Value ?? true;

            HasShop = RegisteredMelons.Any(m => m.MelonAssembly.Assembly.GetName().Name == "MarcosBodyshop");
            if (HasShop) Shop.Register();
            Log.Msg(HasShop ? "The wing and the front lip are under Lights & Looks at Marco's." : "Marco's Bodyshop is not installed; the car stays plain white.");
        }

        public override void OnLateInitializeMelon()
        {
            if (Installed("DealerSubmenu"))
                try { SellInSubmenu(); }
                catch (Exception e) { Log.Warning("Dealer Submenu did not take the car: " + e.Message); }
            if (!Installed("ModManagerPlusCore")) return;
            try { Manager.Register(); }
            catch (Exception e) { Log.Warning("No page in ModManagerPlus: " + e.Message); }
        }

        private static bool Installed(string name) => AppDomain.CurrentDomain.GetAssemblies().Any(a => a.GetName().Name == name);

        /// <summary>Dealer Submenu is optional, so its type stays in this method. Without it, ListAtDealer sells the car.</summary>
        [MethodImpl(MethodImplOptions.NoInlining)]
        private static void SellInSubmenu()
        {
            foreach (string code in CarType.Codes) DealerSubmenu.DealerApi.AddVehicle(code);
            Log.Msg("The RX-7 FD is in Dealer Submenu's menu at Jeremy's.");
        }

        private static bool Drives(KeyHintContext c) => c.Driver && CarType.Is(c.Vehicle);

        public override void OnSceneWasUnloaded(int buildIndex, string sceneName) => Cars.Reset();

        public override void OnUpdate()
        {
            Cars.Update();
            if (GameInput.IsTyping || Singleton<PauseMenu>.InstanceExists && Singleton<PauseMenu>.Instance.IsPaused) return;
            if (Input.GetKeyDown(DriftKey.Value) && Cars.Mine is { } car && car.V.LocalPlayerIsDriver) car.SwitchMode();
        }

        public override void OnFixedUpdate() => Cars.FixedUpdate();
    }
}
