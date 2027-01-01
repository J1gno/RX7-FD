using System.Runtime.CompilerServices;
using ModManagerPlus.Api;

namespace RX7FD
{
    /// <summary>
    /// The page in ModManagerPlus, which is optional. Every type of it stays in Register, so that the mod runs without it.
    /// </summary>
    internal static class Manager
    {
        internal const string Icon = "icon.png", About = "Two drivable RX-7 FDs for Schedule I, stock and wide-body. Deliver in them, drift them, and make them yours. Jeremy sells them.";

        [MethodImpl(MethodImplOptions.NoInlining)]
        internal static void Register()
        {
            // shortcut: no NexusModId, so no update hint; add it here and as MMP.NexusId in Core.cs once the mod has a page on Nexus Mods.
            var mod = Mmp.Register(new MmpModInfo("j1gno.rx7fd", "RX-7 FD")
            {
                DescriptionEn = About, IconResource = Icon, AccentColor = "#F0A030",
                PreferenceCategories = new[] { "RX7FD" },
            });
            if (mod == null) { Core.Log.Warning("ModManagerPlus did not take the page of this mod."); return; }
            mod.MainPage.AddSection("general", "General", null).Setting("drift_key", Core.DriftKey).Applies(MmpApplies.Live);
        }
    }
}
