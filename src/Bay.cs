using System;
using Chassis.Api;
using Il2CppScheduleOne.Interaction;
using Il2CppScheduleOne.Vehicles;
using UnityEngine;

namespace RX7FD
{
    /// <summary>
    /// The hood and what is under it. Chassis swings the hood and tells every player, also who joins later. The engine
    /// bay is switched off while it is closed, so a closed car costs nothing more than before.
    /// </summary>
    internal sealed class Bay
    {
        internal const string Lid = "hood";
        /// <summary>How far the hood opens, in degrees; OPEN in tools/prepare.py.</summary>
        internal const float HoodAngle = 50f;
        /// <summary>Nobody sees a belt run from further away than this.</summary>
        private const float Near = 25f;

        private static readonly int Picture = Shader.PropertyToID("_BaseMap_ST");

        private readonly LandVehicle _v;
        private readonly Transform _hood, _hook, _rod, _engine, _fanL, _fanR, _crank, _water, _alt, _ac;
        private readonly GameObject _bay, _under, _dashEnds;
        private readonly Quaternion _restHood, _restRod;
        private readonly MeshRenderer _belt, _beltAc;
        private readonly MaterialPropertyBlock _run = new();
        private readonly InteractableObject _prompt;
        private float _turn, _asked = -1f;
        private bool _shown;

        /// <summary>The hood is open, or on its way there.</summary>
        internal bool Open { get; private set; }

        internal Bay(LandVehicle v, Transform model)
        {
            _v = v;
            _hood = model.Find("hood"); _hook = _hood.Find("hood_hook"); _under = _hood.Find("hood_under").gameObject;
            var bay = model.Find("bay");
            _bay = bay.gameObject; _dashEnds = model.Find("dash_ends").gameObject;
            _rod = bay.Find("rod"); _engine = bay.Find("motor");
            _fanL = bay.Find("fan_l"); _fanR = bay.Find("fan_r"); _water = _engine.Find("pulley_water"); _crank = _engine.Find("pulley_crank"); _alt = _engine.Find("pulley_alt"); _ac = _engine.Find("pulley_ac");
            _belt = _engine.Find("belt").GetComponent<MeshRenderer>(); _beltAc = _engine.Find("belt_ac").GetComponent<MeshRenderer>();
            _restRod = _rod.localRotation;
            // Chassis may hold it open already, for whoever joins late; closed is how the model file has it.
            var spot = CarModel.File.Find("hood");
            _restHood = new Quaternion(spot.Rot[0], spot.Rot[1], spot.Rot[2], spot.Rot[3]);
            _prompt = Prompt(model);
        }

        /// <summary>A target of its own over the hood; it goes before the car's own "enter" there.</summary>
        private InteractableObject Prompt(Transform model)
        {
            var go = new GameObject("RX-7 hood");
            go.SetActive(false);
            go.layer = _v.intObj.gameObject.layer;
            go.transform.SetParent(model, false);
            go.transform.localPosition = new Vector3(0f, 0.86f, 1.645f);
            var box = go.AddComponent<BoxCollider>();
            box.isTrigger = true;
            // The game skips a target that starts inside a solid, and the car's solid shape reaches 0.99 m up and 2.29 m forward here.
            box.size = new Vector3(1.45f, 0.48f, 1.39f);
            var i = go.AddComponent<InteractableObject>();
            i.Priority = 1;
            i.MaxInteractionRange = 3f;
            i.SetMessage("Open Hood");
            i.onHovered.AddListener((Action)Hovered);
            i.onInteractStart.AddListener((Action)(() => Ask(!ChassisApi.PartOpen(_v, Lid))));
            go.SetActive(true);
            return i;
        }

        private void Hovered()
        {
            // Cars that are not a player's stay shut, as their doors do.
            _prompt.SetInteractableState(_v.IsPlayerOwned ? InteractableObject.EInteractableState.Default : InteractableObject.EInteractableState.Disabled);
            _prompt.SetMessage(ChassisApi.PartOpen(_v, Lid) ? "Close Hood" : "Open Hood");
        }

        private void Ask(bool open)
        {
            if (!_v.IsPlayerOwned) return;
            _asked = Time.time;
            ChassisApi.SetPart(_v, Lid, open);
        }

        internal void Update(float rpm)
        {
            Open = ChassisApi.PartOpen(_v, Lid);
            // Driving off shuts it. The answer takes a moment, so it is not asked for again every frame.
            if (Open && _v.LocalPlayerIsDriver && Mathf.Abs(_v.Speed_Kmh) > 4f && Time.time > _asked + 1f) Ask(false);

            if (!Open && !_shown) return;
            float lifted = Quaternion.Angle(_restHood, _hood.localRotation) / HoodAngle;
            bool show = Open || lifted > 0.002f;
            if (_shown != show) { _shown = show; _bay.SetActive(show); _under.SetActive(show); _dashEnds.SetActive(!show); }
            if (!show) return;

            // The rod swings up while the hood does the last bit of its way.
            float up = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.7f, 1f, lifted));
            var to = _bay.transform.InverseTransformPoint(_hook.position) - _rod.localPosition;
            _rod.localRotation = Quaternion.Slerp(_restRod, Quaternion.FromToRotation(Vector3.right, to), up);

            var eye = Camera.main;
            if (rpm <= 0f || eye == null || (eye.transform.position - _bay.transform.position).sqrMagnitude > Near * Near) return;
            // Slower than life: at its real speed a pulley seems to stand still or turn back on a 60 Hz screen.
            float speed = 900f * Mathf.Sqrt(rpm / Gearbox.Idle);
            _turn = (_turn + speed * Time.deltaTime) % 36000f;
            _crank.localRotation = Quaternion.Euler(0f, 0f, _turn);
            _water.localRotation = Quaternion.Euler(0f, 0f, _turn * 1.27f);
            _alt.localRotation = Quaternion.Euler(0f, 0f, _turn * 2.03f);
            _ac.localRotation = Quaternion.Euler(0f, 0f, _turn * 1.27f);
            // The radiator's fans are electric: always the same speed.
            _fanL.localRotation = _fanR.localRotation = Quaternion.Euler(0f, 0f, Time.time * 1100f % 360f);
            _run.SetVector(Picture, new Vector4(1f, 1f, -_turn / 360f * 3.7f % 1f, 0f));
            _belt.SetPropertyBlock(_run);
            _beltAc.SetPropertyBlock(_run);
            float t = Time.time * Mathf.Sqrt(rpm / Gearbox.Idle);
            _engine.localRotation = Quaternion.Euler(0.06f * Mathf.Sin(t * 71f), 0f, 0.16f * Mathf.Sin(t * 57f) + 0.08f * Mathf.Sin(t * 83f));
        }
    }
}
