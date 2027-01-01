using System;
using System.Runtime.CompilerServices;
using Chassis.Api;
using Il2CppScheduleOne.Vehicles;

namespace RX7FD
{
    /// <summary>
    /// The gears Chassis gives the car: automatic or by hand, with the driver's hand on the lever. A Chassis from before it had
    /// gears lacks these types and methods, and .NET looks for them when a method that names them first runs. So they are named
    /// only in the small methods at the end, which run only behind <see cref="Has"/>.
    /// </summary>
    internal static class Gears
    {
        private static readonly bool Has = typeof(ChassisApi).GetMethod("SetTransmission") != null;

        internal static void Register()
        {
            if (Has) Set();
            else Core.Log.Msg("This Chassis has no gears; the car drives without them.");
        }

        /// <summary>A player drives this car with gears. Everything else keeps the gears that are only heard.</summary>
        internal static bool Driven(LandVehicle v) => Has && v.DriverPlayer != null && On(v);

        internal static float Rpm(LandVehicle v) => Math.Clamp(ChassisApi.ReadGauge(v, "rpm").Value, Gearbox.Idle, Gearbox.Limit);

        internal static bool Neutral(LandVehicle v) => Gear(v) == 0;

        /// <summary>Whether throttle reaches the wheels: not in neutral, nor against the rev limit, which top gear does not have.</summary>
        internal static bool Pulls(LandVehicle v)
        {
            if (!Driven(v)) return true;
            int gear = Gear(v);
            return gear != 0 && (gear == Gearbox.Ratios.Length || Rpm(v) < Gearbox.Limit);
        }

        [MethodImpl(MethodImplOptions.NoInlining)]
        private static void Set()
        {
            foreach (string code in CarType.Codes) ChassisApi.SetTransmission(code, new TransmissionProfile
            {
                Ratios = Gearbox.Ratios, ReverseRatio = 3.288f, IdleRpm = Gearbox.Idle, RedlineRpm = Gearbox.Limit,
                Lever = new LeverProfile { Path = "gear_stick" },
            });
        }

        [MethodImpl(MethodImplOptions.NoInlining)]
        private static bool On(LandVehicle v) => ChassisApi.HasGears(v);

        [MethodImpl(MethodImplOptions.NoInlining)]
        private static int Gear(LandVehicle v) => ChassisApi.Gear(v);
    }
}
