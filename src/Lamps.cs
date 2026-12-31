namespace RX7FD
{
    /// <summary>How the indicators beat.</summary>
    internal static class Lamps
    {
        /// <summary>How long the indicator stalk is busy after a press, and how long the relay takes to the first flash.</summary>
        internal const float StalkTime = 0.7f, Relay = 0.18f;
        private const float Period = 0.66f;

        /// <summary>Whether the indicators are lit this long after the signal changed.</summary>
        internal static bool Blinks(float since) => since >= Relay && (since - Relay) % Period < Period * 0.5f;
    }
}
