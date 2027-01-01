using System;
using Chassis.Api;
using Il2CppInterop.Runtime.InteropTypes.Arrays;
using UnityEngine;

namespace RX7FD
{
    /// <summary>
    /// The live mirrors of one car. Chassis lays a rectangular glass on each plate; here it gets the shape of the model's own mirror face,
    /// so the picture fills the housing.
    /// </summary>
    internal sealed class Mirrors
    {
        private readonly Transform _car, _model;
        private readonly Transform[] _plates = new Transform[Mirror.All.Length];
        private readonly MeshFilter[] _glass = new MeshFilter[Mirror.All.Length];
        private static readonly System.Collections.Generic.Dictionary<(CarFile, int), Mesh> _shapes = new();   // the two cars' mirrors differ
        private readonly CarFile _file;
        private float _next;

        internal Mirrors(Transform car, Transform model, CarFile file) { _car = car; _model = model; _file = file; }

        /// <summary>The plate Chassis finds by its name, as on the game's own cars.</summary>
        internal static KitPart Plate(int i)
        {
            var m = Mirror.All[i];
            return new KitPart { Kind = "mirror", Name = m.Plate, Position = new Vector3(m.X, m.Y, m.Z), Rotation = new Vector3(m.Pitch, m.Yaw, 0f), Size = new Vector3(m.Width, m.Height, Mirror.Depth) };
        }

        /// <summary>Chassis makes the glass when somebody first comes near, and again after its settings change, so this looks twice a second.</summary>
        internal void Update()
        {
            if (Time.time < _next) return;
            _next = Time.time + 0.5f;
            for (int i = 0; i < _plates.Length; i++)
            {
                if (_glass[i] != null) continue;
                if (_plates[i] == null && (_plates[i] = Find(Mirror.All[i].Plate)) == null) { _next = Time.time + 2f; continue; }
                // The housing is the model's own.
                var box = _plates[i].GetComponent<MeshRenderer>();
                if (box != null) box.enabled = false;
                var glass = _plates[i].Find(Mirror.All[i].Plate + "Glass");
                if (glass == null) continue;
                _glass[i] = glass.GetComponent<MeshFilter>();
                if (!_shapes.TryGetValue((_file, i), out var shape) || shape == null) _shapes[(_file, i)] = shape = Shape(i);
                _glass[i].sharedMesh = shape;
            }
        }

        private Transform Find(string name)
        {
            foreach (var t in _car.GetComponentsInChildren<Transform>(true)) if (t.name == name) return t;
            return null;
        }

        /// <summary>The model's face, seen from the plate, with the picture laid over it the way Chassis does: flipped left to right.</summary>
        private Mesh Shape(int i)
        {
            var m = Mirror.All[i];
            var node = _file.Find(m.Face);
            var face = _model.Find(m.Face);
            int count = node.Verts.Length / 3;
            var v = new Il2CppStructArray<Vector3>(count);
            var uv = new Il2CppStructArray<Vector2>(count);
            for (int k = 0; k < count; k++)
            {
                var p = _plates[i].InverseTransformPoint(face.TransformPoint(new Vector3(node.Verts[k * 3], node.Verts[k * 3 + 1], node.Verts[k * 3 + 2])));
                v[k] = p - Vector3.forward * 0.001f;
                uv[k] = new Vector2(0.5f - p.x / (m.Width - 0.016f), 0.5f + p.y / (m.Height - 0.016f));
            }
            var mesh = new Mesh { name = "rx7fd_live_" + m.Face, hideFlags = HideFlags.DontUnloadUnusedAsset };
            mesh.vertices = v; mesh.uv = uv;
            mesh.SetTriangles(new Il2CppStructArray<int>(node.Subs[0].Tris), 0);
            mesh.RecalculateNormals(); mesh.RecalculateBounds();
            return mesh;
        }
    }
}
