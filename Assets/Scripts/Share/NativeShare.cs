using System;
using System.Runtime.InteropServices;
using UnityEngine;

namespace Cannons.Share
{
    /// <summary>
    /// Opens the platform's share sheet, or copies to the clipboard where there is none.
    /// Android: ACTION_SEND chooser. Web: navigator.share, else navigator.clipboard (CannonsShare.jslib).
    /// PC/editor: clipboard only. Failures never throw at the caller: the link is always also shown on
    /// screen, so the player can still copy it by hand.
    /// </summary>
    public static class NativeShare
    {
        public enum Result { Shared, Copied, Failed }

        /// <param name="text">Full message, link included (some apps ignore the separate url).</param>
        /// <param name="chooserTitle">Title of the Android chooser.</param>
        public static Result Share(string text, string url, string chooserTitle)
        {
            try
            {
#if UNITY_ANDROID && !UNITY_EDITOR
                ShareAndroid(text, chooserTitle);
                return Result.Shared;
#elif UNITY_WEBGL && !UNITY_EDITOR
                if (CN_Share(text, url) == 1) return Result.Shared;
                return Copy(url);
#else
                return Copy(url);
#endif
            }
            catch (Exception e)
            {
                Debug.LogException(e);
                return Copy(url);
            }
        }

        public static Result Copy(string text)
        {
            try
            {
#if UNITY_WEBGL && !UNITY_EDITOR
                // The browser clipboard needs the async API; systemCopyBuffer only works inside Unity
                return CN_Copy(text) == 1 ? Result.Copied : Result.Failed;
#else
                GUIUtility.systemCopyBuffer = text;
                return Result.Copied;
#endif
            }
            catch (Exception e)
            {
                Debug.LogException(e);
                return Result.Failed;
            }
        }

#if UNITY_ANDROID && !UNITY_EDITOR
        private static void ShareAndroid(string text, string chooserTitle)
        {
            using (var intentClass = new AndroidJavaClass("android.content.Intent"))
            using (var intent = new AndroidJavaObject("android.content.Intent"))
            {
                intent.Call<AndroidJavaObject>("setAction", intentClass.GetStatic<string>("ACTION_SEND"));
                intent.Call<AndroidJavaObject>("setType", "text/plain");
                intent.Call<AndroidJavaObject>("putExtra", intentClass.GetStatic<string>("EXTRA_TEXT"), text);
                using (var chooser = intentClass.CallStatic<AndroidJavaObject>("createChooser", intent, chooserTitle))
                using (var player = new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
                using (var activity = player.GetStatic<AndroidJavaObject>("currentActivity"))
                    activity.Call("startActivity", chooser);
            }
        }
#endif

#if UNITY_WEBGL && !UNITY_EDITOR
        [DllImport("__Internal")] private static extern int CN_Share(string text, string url);
        [DllImport("__Internal")] private static extern int CN_Copy(string text);
#endif
    }
}
