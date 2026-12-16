/* Comments under blog posts (/blog/<slug>/), served by the comment-sidecar backend on
   comments.mycafe24.com (PHP + MySQL). The thread key is the post slug (data-page-id), so a
   thread survives URL changes. On a local preview the comments go to that origin's own site key,
   because the backend only accepts writes whose site matches the page origin. */
(function () {
  var box = document.getElementById("comment-sidecar");
  if (!box) return;
  var local = /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname);
  var s = document.createElement("script");
  s.src = "https://comments.mycafe24.com/comment-sidecar-js-delivery.php?lang=" +
    encodeURIComponent(box.dataset.lang || "ko");
  s.async = true;
  s.dataset.site = local ? location.origin : "https://nam.md";
  s.dataset.pageId = box.dataset.pageId;
  s.onerror = function () {
    box.innerHTML = '<p class="cs-unavailable">댓글을 불러오지 못했습니다.</p>';
  };
  document.body.appendChild(s);
})();
