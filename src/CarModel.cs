using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using Il2CppInterop.Runtime.InteropTypes.Arrays;
using Il2CppScheduleOne.Vehicles;
using UnityEngine;
using UnityEngine.Rendering;

namespace RX7FD
{
    /// <summary>Turns rx7.bin into Unity objects.</summary>
    internal static class CarModel
    {
        internal const string Root = "RX7";
        internal static CarFile File { get; private set; }
        /// <summary>Ver. 2, with the wide-body kit: all of its parts, of which most are the first car's own.</summary>
        internal static CarFile Wide { get; private set; }
        internal static CarFile Of(LandVehicle v) => CarType.IsWide(v) ? Wide : File;

        private static readonly Dictionary<string, Material> _mats = new();

        private static readonly Dictionary<CarFile.Node, Mesh> _meshes = new();

        internal static Material Mat(string name) => _mats[name];

        internal static Stream Resource(string name) => Assembly.GetExecutingAssembly().GetManifestResourceStream(name);

        internal static void Load()
        {
            using var s = Resource("rx7.bin");
            File = CarFile.Read(s);
            using var w = Resource("rx7_wide.bin");
            Wide = CarFile.Read(w, File);
        }

        /// <summary>Builds the model below <paramref name="parent"/>. Every car shares meshes and materials, and ver. 2 what it has in common with the first.</summary>
        internal static Dictionary<string, Transform> Build(CarFile file, Transform parent, int layer, Material donor)
        {
            if (_mats.Count == 0) Materials(donor);
            var made = new Transform[file.Nodes.Count];
            var byName = new Dictionary<string, Transform>();
            for (int i = 0; i < made.Length; i++)
            {
                var n = file.Nodes[i];
                var go = new GameObject(n.Name) { layer = layer };
                var t = go.transform;
                t.SetParent(n.Parent < 0 ? parent : made[n.Parent], false);
                t.localPosition = new Vector3(n.Pos[0], n.Pos[1], n.Pos[2]);
                t.localRotation = new Quaternion(n.Rot[0], n.Rot[1], n.Rot[2], n.Rot[3]);
                made[i] = byName[n.Name] = t;
                if (n.Verts.Length == 0) continue;
                if (!_meshes.TryGetValue(n, out var mesh)) _meshes[n] = mesh = Mesh(n);
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                var mats = new Il2CppReferenceArray<Material>(n.Subs.Count);
                for (int m = 0; m < mats.Length; m++) mats[m] = _mats[n.Subs[m].Mat];
                go.AddComponent<MeshRenderer>().sharedMaterials = mats;
            }
            return byName;
        }

        private static void Materials(Material donor)
        {
            var textures = new Dictionary<string, Texture2D>();
            foreach (var t in Wide.Textures)
            {
                var tex = Keep(new Texture2D(2, 2, TextureFormat.RGBA32, true) { name = t.Key, wrapMode = TextureWrapMode.Repeat });
                ImageConversion.LoadImage(tex, new Il2CppStructArray<byte>(t.Value), false);
                tex.Compress(true);
                tex.Apply(false, true);
                textures[t.Key] = tex;
            }
            foreach (var m in Wide.Mats)
            {
                var mat = Keep(new Material(donor) { name = m.Name });
                var c = new Color(m.R, m.G, m.B, m.A);
                if (m.A < 0.99f) Clear(mat);
                mat.color = c;
                mat.SetColor("_BaseColor", c);
                // The donor's gloss map belongs to its own mesh and would override the two numbers below.
                mat.DisableKeyword("_METALLICSPECGLOSSMAP");
                mat.SetTexture("_MetallicGlossMap", null);
                mat.SetFloat("_Metallic", m.Metallic);
                mat.SetFloat("_Smoothness", m.Smoothness);
                mat.SetTexture("_BaseMap", m.Texture != "" ? textures[m.Texture] : null);
                if (m.Emission > 0f) { mat.EnableKeyword("_EMISSION"); mat.SetColor("_EmissionColor", c * m.Emission); if (m.Texture != "") mat.SetTexture("_EmissionMap", textures[m.Texture]); }
                _mats[m.Name] = mat;
            }
            var amber = _mats["amber_on"] = Keep(new Material(_mats["amber"]) { name = "amber_on" });
            amber.EnableKeyword("_EMISSION");
            amber.SetColor("_EmissionColor", new Color(1f, 0.42f, 0f) * 4f);
        }

        /// <summary>The settings of the game's own car glass (Car_Glass), so the shader variant is sure to be in the build.</summary>
        private static void Clear(Material m)
        {
            m.SetFloat("_Surface", 1f);
            m.SetFloat("_SrcBlend", (float)BlendMode.One);
            m.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
            m.SetFloat("_ZWrite", 0f);
            m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            m.EnableKeyword("_ALPHAPREMULTIPLY_ON");
            m.SetOverrideTag("RenderType", "Transparent");
            m.renderQueue = (int)RenderQueue.Transparent;
        }

        private static Mesh Mesh(CarFile.Node n)
        {
            int count = n.Verts.Length / 3;
            var v = new Il2CppStructArray<Vector3>(count);
            var nor = new Il2CppStructArray<Vector3>(count);
            var uv = new Il2CppStructArray<Vector2>(count);
            for (int i = 0; i < count; i++)
            {
                v[i] = new Vector3(n.Verts[i * 3], n.Verts[i * 3 + 1], n.Verts[i * 3 + 2]);
                nor[i] = new Vector3(n.Normals[i * 3], n.Normals[i * 3 + 1], n.Normals[i * 3 + 2]);
                uv[i] = new Vector2(n.Uvs[i * 2], n.Uvs[i * 2 + 1]);
            }
            var mesh = Keep(new Mesh { name = "rx7fd_" + n.Name });
            if (count > 65535) mesh.indexFormat = IndexFormat.UInt32;
            mesh.vertices = v; mesh.normals = nor; mesh.uv = uv;
            mesh.subMeshCount = n.Subs.Count;
            for (int m = 0; m < n.Subs.Count; m++) mesh.SetTriangles(new Il2CppStructArray<int>(n.Subs[m].Tris), m);
            mesh.RecalculateBounds();
            mesh.RecalculateTangents();
            return mesh;
        }

        /// <summary>The template lives for the whole session, so scene changes must not unload what it uses.</summary>
        private static T Keep<T>(T o) where T : UnityEngine.Object { o.hideFlags = HideFlags.DontUnloadUnusedAsset; return o; }
    }
}
