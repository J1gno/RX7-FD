using System;
using System.Collections.Generic;
using Chassis.Api;
using Il2CppScheduleOne;
using Il2CppScheduleOne.DevUtilities;
using Il2CppScheduleOne.Vehicles;
using UnityEngine;
using Object = UnityEngine.Object;

namespace RX7FD
{
    /// <summary>One RX-7 in the world: pop-ups, hood, indicators, engine note, drift mode and options.</summary>
    internal sealed class Car
    {
        private const float HatchAngle = 55f;
        internal readonly LandVehicle V;
        private readonly Dictionary<string, MeshRenderer> _meshes;
        private readonly Transform _popL, _popR, _speedo, _revs, _hatch;
        private readonly Quaternion _restL, _restR, _restNeedle, _restHatch;
        private float _speed, _rpm, _open;
        private readonly VehicleLights _lights;
        private readonly EngineSound _engine;
        private readonly Signals _signals;
        private float _up;
        private readonly float _rate;
        private float _slip, _slipRate, _grip = 1f;
        private bool _loose, _previewed, _drives;
        private float _hand;
        private string _shown;
        private readonly Bay _bay;
        private readonly Ignition _key;
        private readonly Mirrors _mirrors;

        internal Car(LandVehicle v)
        {
            V = v;
            var model = v.transform.Find(CarModel.Root);
            _meshes = Options.Meshes(v);
            _rate = v.steerRate;
            _popL = model.Find("popup_l"); _popR = model.Find("popup_r");
            _restL = _popL.localRotation; _restR = _popR.localRotation;
            _speedo = model.Find("needle_speed"); _revs = model.Find("needle_rpm");
            _restNeedle = _speedo.localRotation;
            _hatch = model.Find("hatch"); _restHatch = _hatch.localRotation;
            _lights = v.GetComponent<VehicleLights>();
            _up = _lights.HeadlightsOn && !CarType.IsWide(v) ? 1f : 0f;
            Pose();
            Refresh();
            _engine = new EngineSound(v);
            _bay = new Bay(v, model);
            _key = new Ignition(v, model);
            _mirrors = new Mirrors(v.transform, model, CarModel.Of(v));
            if (Signals.Own) _signals = new Signals(model, v);
        }

        internal void Tidy() => _key.Tidy();

        internal void Signal(int side) => _signals?.Set(side);

        internal bool Drift => CarType.Drifts(V);

        /// <summary>Chassis lets only the owner change a car. Whoever borrows it chooses for as long as they drive, on their own machine, which is the one that simulates it.</summary>
        internal void SwitchMode()
        {
            bool drift = !Drift;
            if (!ChassisApi.IsMine(V)) ChassisApi.PreviewTuning(V, CarType.DriftKey, drift ? CarType.DriftPart : "");
            else if (drift) ChassisApi.InstallPart(V, CarType.DriftPart);
            else ChassisApi.RemovePart(V, CarType.DriftSlot);
        }

        internal void Refresh() { _shown = Options.Shown(V); Options.Apply(_meshes, V); }

        internal void Update()
        {
            _bay.Update(_engine.Rpm);
            _key.Update();
            _mirrors.Update();
            _engine.Update(_key.On);
            // One look after the preview ended too, to take it back.
            bool preview = ChassisApi.IsPreviewing(V);
            if ((preview || _previewed) && Options.Shown(V) != _shown) Refresh();
            _previewed = preview;
            _signals?.Update(V.LocalPlayerIsInVehicle);
            // After you get out they still fall back to zero.
            if (V.LocalPlayerIsInVehicle || _speed > 0.1f || _rpm > 0.1f) Needles();
            Hatch();
            Steer();
            float to = _lights.HeadlightsOn ? 1f : 0f;
            // Ver. 2 has fixed headlights.
            if (_up == to || CarType.IsWide(V)) return;
            _up = Mathf.MoveTowards(_up, to, Time.deltaTime / 0.55f);
            Pose();
        }

        /// <summary>The needles follow the speed the game displays and the revs you hear, a little lazily like real ones.</summary>
        private void Needles()
        {
            float ease = 1f - Mathf.Exp(-12f * Time.deltaTime);
            _speed = Mathf.Lerp(_speed, Gauges.Speed(Mathf.Abs(V.Speed_Kmh) * LandVehicle.SPEED_DISPLAY_MULTIPLIER), ease);
            _rpm = Mathf.Lerp(_rpm, Gauges.Revs(_engine.Rpm), ease);
            _speedo.localRotation = _restNeedle * Quaternion.AngleAxis(_speed, Vector3.up);
            _revs.localRotation = _restNeedle * Quaternion.AngleAxis(_rpm, Vector3.up);
        }

        /// <summary>Follows the lid of the Shitbox underneath: the game opens it, with its sound, for whoever looks inside and at police searches.</summary>
        private void Hatch()
        {
            var lid = V.Trunk;
            float to = lid != null && lid.IsOpen ? 1f : 0f;
            if (_open == to) return;
            _open = Mathf.MoveTowards(_open, to, Time.deltaTime / 0.7f);
            _hatch.localRotation = _restHatch * Quaternion.Euler(HatchAngle * Mathf.SmoothStep(0f, 1f, _open), 0f, 0f);
        }

        private void Pose()
        {
            var up = CarType.Raised(Mathf.SmoothStep(0f, 1f, _up));
            _popL.localRotation = _restL * up;
            _popR.localRotation = _restR * up;
        }

        /// <summary>
        /// The game steers toward a largest angle at a fixed rate; both follow the speed here, through the game's own
        /// override. The stock cars are slow enough to do without.
        /// </summary>
        private void Steer()
        {
            if (V.LocalPlayerIsDriver != _drives)
            {
                _drives = V.LocalPlayerIsDriver;
                _slip = _slipRate = 0f; _grip = 1f;
                if (!_drives) { V.ResetMaxSteerAngle(); V.steerRate = _rate; ChassisApi.EndPreview(V, CarType.DriftKey); }
            }
            if (!_drives) return;
            float kmh = Mathf.Abs(V.Speed_Kmh);
            float most = DriftMath.Lock(kmh, V.maxSteeringAngle, Drift ? _slip : 0f, GameInput.MotionAxis.x);
            V.OverrideMaxSteerAngle(most / (Core.ChassisSteers ? DriftMath.ChassisShare(kmh, V.TopSpeed) : 1f));
            V.steerRate = DriftMath.Rate(most);
        }

        /// <summary>Only the driver's machine simulates the car, so only there the tyres change and slides are steadied.</summary>
        internal void FixedUpdate()
        {
            // Chassis reads the stock car the first time a part changes it, a frame after the mode does. The part's wider steering shows
            // that it has; a handbrake loosened before then would pass for the stock one until the game restarts.
            bool drives = V.LocalPlayerIsDriver, drift = drives && Drift && V.maxSteeringAngle > DriftMath.StockLock + 1f, lever = V.HandbrakeApplied;
            Vector3 go = V.transform.InverseTransformDirection(V.Rb.velocity);
            float kmh = go.magnitude * 3.6f, slip = kmh > 5f && go.z > 0f ? DriftMath.Slip(go.x, go.z) : 0f;
            float steer = Mathf.Clamp(V.CurrentSteerAngle / DriftMath.Lock(kmh, V.maxSteeringAngle, drift ? slip : 0f, V.CurrentSteerAngle), -1f, 1f);
            // The slide is only pushed along by an engine that pulls.
            float throttle = drift && !Gears.Pulls(V) ? 0f : V.currentThrottle;
            // Pulling the handbrake in drift mode asks for a slide just like the throttle does.
            float gas = drift && lever ? 1f : throttle;
            if (drift || _loose)
            {
                if (V.handBrakeForce != DriftMath.DriftHandbrake) _hand = V.handBrakeForce;
                V.handBrakeForce = drift ? DriftMath.DriftHandbrake : _hand;
                _loose = drift;
                // Eased, because a key throttle is all or nothing and the tyres would let go with a jerk.
                _grip = Mathf.MoveTowards(_grip, drift ? DriftMath.RearGrip(gas, steer, lever) : 1f, 1.5f * Time.fixedDeltaTime);
                foreach (var w in V.Wheels)
                {
                    if (w.IsSteerWheel) continue;
                    // Writes the game's grip for rain, handbrake and tuning first; drift mode only scales it.
                    w.ApplyFriction();
                    if (!drift) continue;
                    var side = w.wheelCollider.sidewaysFriction;
                    side.stiffness *= _grip;
                    w.wheelCollider.sidewaysFriction = side;
                }
            }
            if (!drives) return;

            _slipRate = Mathf.Lerp(_slipRate, (slip - _slip) / Time.fixedDeltaTime, 0.2f);
            _slip = slip;
            // In casual mode the handbrake may turn the car around, and in the air there is nothing to steer against.
            if (lever && !drift || !V._driveWheels[0].IsWheelGrounded()) return;
            float turn = DriftMath.Hold(drift, slip, _slipRate, steer, gas, kmh);
            if (turn != 0f) V.Rb.AddRelativeTorque(new Vector3(0f, turn, 0f), ForceMode.Acceleration);
            if (drift) V.Rb.AddForce(V.Rb.velocity.normalized * DriftMath.Carry(slip, throttle, kmh), ForceMode.Acceleration);
        }
    }

    internal static class Cars
    {
        private static readonly List<Car> _all = new();
        private static readonly HashSet<int> _broken = new();
        private static float _nextScan;
        private static bool _listed;

        internal static void Reset() { _all.Clear(); _broken.Clear(); _listed = false; }

        internal static void Signal(LandVehicle v, int side) => _all.Find(c => c.V == v)?.Signal(side);

        internal static Car Mine => _all.Find(c => c.V != null && c.V.LocalPlayerIsInVehicle);

        internal static LandVehicle ById(int net) => _all.Find(c => c.V != null && c.V.ObjectId == net)?.V;

        internal static void Refresh(LandVehicle v) => _all.Find(c => c.V == v)?.Refresh();

        internal static void Update()
        {
            if (Time.time >= _nextScan) { _nextScan = Time.time + 0.5f; Scan(); }
            foreach (var c in _all) if (c.V != null) c.Update();
            Hud.Show(Mine);
        }

        internal static void FixedUpdate()
        {
            foreach (var c in _all) if (c.V != null) c.FixedUpdate();
        }

        private static void Scan()
        {
            if (!NetworkSingleton<VehicleManager>.InstanceExists) return;
            CarType.KeepName();
            if (!_listed) _listed = CarType.ListAtDealer();
            _all.RemoveAll(c => c.V == null);
            foreach (var v in NetworkSingleton<VehicleManager>.Instance.AllVehicles)
            {
                if (!CarType.Is(v) || _all.Exists(c => c.V == v) || _broken.Contains(v.GetInstanceID())) continue;
                try { _all.Add(new Car(v)); }
                catch (Exception e) { Core.Log.Error("An RX-7 could not be set up: " + e); _broken.Add(v.GetInstanceID()); }
            }
            foreach (var c in _all) c.Tidy();
        }
    }
}
