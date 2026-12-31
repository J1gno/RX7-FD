using System;
using Chassis.Api;
using HarmonyLib;
using Il2CppScheduleOne.Vehicles;
using UnityEngine;

namespace RX7FD
{
    /// <summary>
    /// The indicators' beat. Chassis keeps the switch, the keys and the network, but flashes every car on one clock that
    /// never restarts, so changing sides picks up mid-flash. This car counts from the moment the signal changed.
    /// </summary>
    internal sealed class Signals
    {
        private readonly MeshRenderer _left, _right;
        private int _side;
        private float _since;
        private bool _lit;
        private static float _nextPress;

        /// <summary>False when Chassis no longer has the relay this mod stands in for; then Chassis does all of it.</summary>
        internal static bool Own { get; private set; }

        internal static void Install(HarmonyLib.Harmony harmony)
        {
            try
            {
                var relay = AccessTools.Method(typeof(ChassisApi).Assembly.GetType("Chassis.Vehicles.Indicators"), "Relay");
                if (relay == null) { Core.Log.Warning("Chassis changed its indicator relay; the indicators keep Chassis's own beat."); return; }
                harmony.Patch(relay, prefix: new HarmonyMethod(AccessTools.Method(typeof(Signals), nameof(ChassisTicks))));
                ChassisApi.IndicatorChanged += Cars.Signal;
                Own = true;
                var stalk = AccessTools.Method(relay.DeclaringType, "Arrow");
                if (stalk == null) Core.Log.Warning("Chassis changed its indicator keys; the indicators switch without a pause.");
                else harmony.Patch(stalk, prefix: new HarmonyMethod(AccessTools.Method(typeof(Signals), nameof(StalkMoves))));
            }
            catch (Exception e) { Core.Log.Warning("The indicators keep Chassis's own beat: " + e.Message); }
        }

        private static bool ChassisTicks() => Cars.Mine == null;

        /// <summary>A stalk takes a moment to move: presses that come faster do nothing, in this car.</summary>
        private static bool StalkMoves()
        {
            if (Cars.Mine == null) return true;
            if (Time.time < _nextPress) return false;
            _nextPress = Time.time + Lamps.StalkTime;
            return true;
        }

        internal Signals(Transform model, LandVehicle v)
        {
            _left = model.Find("lamp_ind_l").GetComponent<MeshRenderer>();
            _right = model.Find("lamp_ind_r").GetComponent<MeshRenderer>();
            Set(ChassisApi.Indicator(v));
        }

        /// <summary>-1 left, 1 right, 2 both, 0 off.</summary>
        internal void Set(int side) { _side = side; _since = Time.time; _lit = false; Paint(); }

        internal void Update(bool audible)
        {
            bool lit = _side != 0 && Lamps.Blinks(Time.time - _since);
            if (lit == _lit) return;
            _lit = lit;
            Paint();
            if (audible) Cabin.Click(lit);
        }

        private void Paint()
        {
            _left.sharedMaterial = CarModel.Mat(_lit && (_side is -1 or 2) ? "amber_on" : "amber");
            _right.sharedMaterial = CarModel.Mat(_lit && (_side is 1 or 2) ? "amber_on" : "amber");
        }
    }
}
