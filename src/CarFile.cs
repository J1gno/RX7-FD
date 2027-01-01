using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

namespace RX7FD
{
    /// <summary>The car as tools/export.py wrote it. No Unity types, so tests can read it.</summary>
    internal sealed class CarFile
    {
        internal sealed class Mat
        {
            internal string Name, Texture;
            internal float R, G, B, A, Metallic, Smoothness, Emission;
        }

        internal sealed class Node
        {
            internal string Name;
            internal int Parent;
            internal float[] Pos, Rot;
            internal float[] Verts, Normals, Uvs;
            internal readonly List<(string Mat, int[] Tris)> Subs = new();
        }

        internal readonly Dictionary<string, byte[]> Textures = new();
        internal readonly List<Mat> Mats = new();
        internal readonly List<Node> Nodes = new();

        internal Node Find(string name) => Nodes.Find(n => n.Name == name);

        /// <summary>With <paramref name="like"/>, the file holds only the parts in which this car differs from that one.</summary>
        internal static CarFile Read(Stream s, CarFile like = null)
        {
            using var r = new BinaryReader(s, Encoding.UTF8);
            if (new string(r.ReadChars(4)) != "RX7F" || r.ReadInt32() != 1) throw new InvalidDataException("not an rx7.bin of version 1");
            var f = new CarFile();
            if (like != null) { foreach (var t in like.Textures) f.Textures.Add(t.Key, t.Value); f.Mats.AddRange(like.Mats); f.Nodes.AddRange(like.Nodes); }
            for (int n = r.ReadInt32(); n > 0; n--) { string name = Str(r); f.Textures[name] = r.ReadBytes(r.ReadInt32()); }
            for (int n = r.ReadInt32(); n > 0; n--)
                f.Mats.Add(new Mat
                {
                    Name = Str(r), Texture = Str(r), R = r.ReadSingle(), G = r.ReadSingle(), B = r.ReadSingle(), A = r.ReadSingle(),
                    Metallic = r.ReadSingle(), Smoothness = r.ReadSingle(), Emission = r.ReadSingle(),
                });
            for (int n = r.ReadInt32(); n > 0; n--)
            {
                var node = new Node { Name = Str(r), Parent = r.ReadInt32(), Pos = Floats(r, 3), Rot = Floats(r, 4) };
                if (node.Parent >= f.Nodes.Count) throw new InvalidDataException(node.Name + " comes before its parent");
                int verts = r.ReadInt32();
                node.Verts = Floats(r, verts * 3); node.Normals = Floats(r, verts * 3); node.Uvs = Floats(r, verts * 2);
                for (int m = r.ReadInt32(); m > 0; m--)
                {
                    string mat = Str(r);
                    var tris = new int[r.ReadInt32()];
                    Buffer.BlockCopy(r.ReadBytes(tris.Length * 4), 0, tris, 0, tris.Length * 4);
                    node.Subs.Add((mat, tris));
                }
                if (like == null) { f.Nodes.Add(node); continue; }
                int at = f.Nodes.FindIndex(o => o.Name == node.Name);
                if (at < 0) throw new InvalidDataException(node.Name + " is not a part of the other car");
                f.Nodes[at] = node;
            }
            return f;
        }

        private static string Str(BinaryReader r) => Encoding.UTF8.GetString(r.ReadBytes(r.ReadInt32()));

        private static float[] Floats(BinaryReader r, int count)
        {
            var a = new float[count];
            Buffer.BlockCopy(r.ReadBytes(count * 4), 0, a, 0, count * 4);
            return a;
        }
    }
}
