using System;
using System.Reflection;
using Chassis.Api;
using HarmonyLib;
using Il2CppFishNet;
using Il2CppScheduleOne.PlayerScripts;
using Il2CppScheduleOne.Vehicles;
using UnityEngine;

namespace RX7FD
{
    /// <summary>
    /// The key in the lock. Chassis turns it with the driver's hand, tells every player and saves it. There it also starts
    /// by itself with the driver and stops when they get out; on this car the key alone decides, so it can be left running.
    /// </summary>
    internal sealed class Ignition
    {
        internal const string Key = "ignition", Auto = "auto_ignition";
        /// <summary>Degrees between off and on.</summary>
        internal const float Turn = 50f;
        /// <summary>Out of the lock, towards the driver; OUT in tools/inside.py.</summary>
        internal static readonly Vector3 Axis = new Vector3(0.30f, 0.20f, -0.93f).normalized;

        private readonly LandVehicle _v;
        private readonly Transform _key;
        private float _angle;
        private readonly ParticleSystem[] _smoke;
        private readonly Collider[] _solid;
        private readonly float _known = Time.time + 2f;

        /// <summary>The key is on, so the engine runs, with or without a driver.</summary>
        internal bool On { get; private set; }

        // ---- only the driver turns the key; Chassis lets everybody in the car do it ----

        private static FieldInfo _hintId;

        internal static void Install(HarmonyLib.Harmony harmony)
        {
            Hook(harmony, "Instruments.Controls", "HostUse", nameof(HostTakes));
            Hook(harmony, "Seating.HandReach", "Use", nameof(HandMoves));
            Hook(harmony, "Instruments.Controls", "ReachOf", nameof(InReach));
            _hintId = AccessTools.Field(typeof(ChassisApi).Assembly.GetType("Chassis.Vehicles.KeyHints+Entry"), "Id");
            if (_hintId != null) Hook(harmony, "Vehicles.KeyHints", "Consider", nameof(HintShows));
        }

        private static void Hook(HarmonyLib.Harmony harmony, string type, string method, string prefix)
        {
            try { harmony.Patch(AccessTools.Method(typeof(ChassisApi).Assembly.GetType("Chassis." + type), method), prefix: new HarmonyMethod(AccessTools.Method(typeof(Ignition), prefix))); }
            catch (Exception e) { Core.Log.Warning("Chassis changed " + method + "; passengers may be able to use the ignition: " + e.Message); }
        }

        /// <summary>The local player sits in this car, but not at the wheel.</summary>
        private static bool Passenger => Cars.Mine is { } car && !car.V.LocalPlayerIsDriver;

        /// <summary>The host has the last word, also over players without this rule. A player of -1 is a mod.</summary>
        private static bool HostTakes(int __0, string __1, int __2)
        {
            if (__1 != Key || __2 < 0 || Cars.ById(__0) is not { } v) return true;
            foreach (var s in v.Seats)
                if (s != null && s.isDriverSeat && s.Occupant != null && s.Occupant.ObjectId == __2) return true;
            return false;
        }

        /// <summary>A click on the lock or the ignition key: the passenger's hand stays where it is.</summary>
        private static bool HandMoves(LandVehicle __0, ControlProfile __1) => __1.Name != Key || !CarType.Is(__0) || !Passenger;

        /// <summary>Out of reach, so looking at the lock does not offer it.</summary>
        private static bool InReach(ControlProfile __0, ref float __result)
        {
            if (__0.Name != Key || !Passenger) return true;
            __result = -1f;
            return false;
        }

        private static bool HintShows(object __0) => (string)_hintId.GetValue(__0) != "chassis.ignition" || !Passenger;

        internal Ignition(LandVehicle v, Transform model)
        {
            _v = v;
            _key = model.Find("ignition_key");
            var fx = v.GetComponentInChildren<VehicleFX>(true);
            _smoke = fx != null ? fx.exhaustFX : new ParticleSystem[0];
            _solid = System.Array.FindAll<Collider>(v.GetComponentsInChildren<Collider>(true), c => !c.isTrigger);
        }

        internal void Update()
        {
            On = ChassisApi.ControlValue(_v, Key) > 0.5f;
            // Chassis turns a switch only from its first use on, so a key left on would show as off after loading. It turns the
            // empty lock by a hair, for the click, and the key is turned here.
            float to = On ? Turn / 2f : -Turn / 2f;
            if (_angle == to) return;
            _angle = Mathf.MoveTowards(_angle, to, 300f * Time.deltaTime);
            _key.localRotation = Quaternion.AngleAxis(_angle, Axis);
        }

        /// <summary>Twice a second: what the game undoes when somebody gets in or out.</summary>
        internal void Tidy()
        {
            // Using the key once hands the engine over to it. It keeps the position it shows, so a running engine runs on.
            // Chassis lists a new car within a second; asked before that, it searches the whole world for it and the game freezes for a moment.
            if (Time.time > _known && InstanceFinder.IsServer && _v.IsPlayerOwned && ChassisApi.ControlValue(_v, Auto) > 0.5f) ChassisApi.UseControl(_v, Key, On ? 1f : 0f);
            foreach (var p in _smoke)
                if (p != null && p.isEmitting != On) { if (On) p.Play(); else p.Stop(); }
            // You walk with one body and carry a second, solid one that lies in whatever you stand on. It threw the parked car
            // about when somebody jumped on the hood.
            var me = Player.Local;
            if (me == null || me.CapCol == null) return;
            foreach (var c in _solid) if (c != null && !Physics.GetIgnoreCollision(me.CapCol, c)) Physics.IgnoreCollision(me.CapCol, c, true);
        }
    }
}
