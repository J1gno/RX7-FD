namespace RX7FD
{
    /// <summary>
    /// Where the model's two side mirror faces are, in metres in the model's space; tools/prepare.py prints the numbers. Chassis draws its live
    /// picture over the box around a face. No Unity types, so tests can compare it with the model.
    /// </summary>
    internal readonly struct Mirror
    {
        /// <summary>Chassis draws the glass 8 mm smaller than the plate on every side and 1 mm behind the plate's back.</summary>
        private const float Inset = 0.008f;
        internal const float Depth = 0.004f;

        internal readonly string Plate, Face;
        internal readonly float X, Y, Z, Pitch, Yaw, Width, Height;

        /// <param name="pitch">Degrees the face looks up.</param>
        /// <param name="yaw">Degrees it is turned about the up axis, 0 looking straight back.</param>
        private Mirror(string plate, string face, float x, float y, float z, float pitch, float yaw, float wide, float high)
            => (Plate, Face, X, Y, Z, Pitch, Yaw, Width, Height) = (plate, face, x, y, z, pitch, yaw, wide + 2f * Inset, high + 2f * Inset);

        internal static readonly Mirror[] All =
        {
            new("Chassis_SideMirrorL", "glass_l", -0.9078f, 0.9639f, 0.1200f, 1.0f, -16.3f, 0.1978f, 0.1308f),
            new("Chassis_SideMirrorR", "glass_r", 0.9105f, 0.9639f, 0.1200f, 1.0f, 16.3f, 0.1978f, 0.1308f),
            // Not the inside mirror: Chassis draws the whole street once more for it, every frame it is in view, and that is always. The
            // side mirrors take turns.
        };
    }
}
