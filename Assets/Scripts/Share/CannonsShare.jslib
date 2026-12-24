// Web side of NativeShare.cs. Both functions return 1 when the browser API exists (the call then
// runs async), 0 when it does not; the game falls back to copying / showing the link on screen.
mergeInto(LibraryManager.library, {
  CN_Share: function (textPtr, urlPtr) {
    if (!navigator.share) return 0;
    var text = UTF8ToString(textPtr);
    var url = UTF8ToString(urlPtr);
    // AbortError = the player closed the sheet: nothing to report
    navigator.share({ text: text, url: url }).catch(function (e) { if (e.name !== 'AbortError') console.warn('share failed', e); });
    return 1;
  },
  CN_Copy: function (textPtr) {
    // Secure contexts only (the Pages build is https). A rejected write leaves the link on screen.
    if (!navigator.clipboard || !navigator.clipboard.writeText) return 0;
    navigator.clipboard.writeText(UTF8ToString(textPtr)).catch(function (e) { console.warn('copy failed', e); });
    return 1;
  }
});
