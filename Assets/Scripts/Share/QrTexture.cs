
using UnityEngine;

namespace Cannons.Share
{
    /// <summary>QR code as a texture: one texel per module, 4-module light border, point filtering.</summary>
    public static class QrTexture
    {
        // ISO minimum quiet zone; without it phone cameras often fail to lock on
        private const int QuietZone = 4;

        /// Caller owns the texture (Object.Destroy it when the panel closes).
        public static Texture2D Create(string text)
        {
            var qr = QrCode.Encode(text);
            int n = qr.Size + QuietZone * 2;
            var tex = new Texture2D(n, n, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            var pixels = new Color32[n * n];
            var dark = new Color32(0, 0, 0, 255);
            var light = new Color32(255, 255, 255, 255);
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    int qx = x - QuietZone, qy = y - QuietZone;
                    bool isDark = qx >= 0 && qy >= 0 && qx < qr.Size && qy < qr.Size && qr[qx, qy];
                    // Texture rows go bottom-up, QR rows top-down
                    pixels[(n - 1 - y) * n + x] = isDark ? dark : light;
                }
            tex.SetPixels32(pixels);
            tex.Apply(false, true);
            return tex;
        }
    }
}
