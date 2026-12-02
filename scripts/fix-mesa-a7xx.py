# Patch tools/mesa/freedreno-darwin.patch in hackios-xnu-userland so Adreno 750 (A7XX)
# emits a full CCU/cache barrier before every fb_read draw in GMEM mode.
import sys

p = sys.argv[1] if len(sys.argv) > 1 else '/ios/hackios/tools/mesa/freedreno-darwin.patch'
s = open(p).read()

old_hunk = """@@ -445,6 +445,21 @@
        DRAW == DRAW_INDIRECT_OP_INDIRECT_COUNT)
       ctx->batch->barrier |= FD6_WAIT_FOR_ME;
 
+   /* Darwin on redwood: a draw that reads the framebuffer reads it through
+    * UCHE.  Among primitives drawn with FLUSH_PER_OVERLAP the hardware sees
+    * to it that they read what the ones before them wrote, but it knows
+    * nothing of what was drawn before that mode was on: the first triangle
+    * to read the framebuffer after a draw that did not, read (with GMEM)
+    * pixels of another tile.  Seen on a642l with CoreAnimation, which draws
+    * a label's shadow that way over icons drawn the ordinary way: the first
+    * triangle of each such quad was wrong, the second right.  A CCU colour
+    * flush before the draw mends it, and so does a UCHE invalidate alone;
+    * the first such draw gets both, as a framebuffer barrier would give.
+    */
+   if (unlikely(emit.fs->fb_read) && !ctx->batch->prev_draw_read_fb)
+      ctx->batch->barrier |= FD6_FLUSH_CCU_COLOR | FD6_INVALIDATE_CACHE;
+   ctx->batch->prev_draw_read_fb = emit.fs->fb_read;
+"""

new_hunk = """@@ -445,6 +445,22 @@
        DRAW == DRAW_INDIRECT_OP_INDIRECT_COUNT)
       ctx->batch->barrier |= FD6_WAIT_FOR_ME;
 
+   /* Darwin on redwood: a draw that reads the framebuffer reads it through
+    * UCHE.  Among primitives drawn with FLUSH_PER_OVERLAP the hardware sees
+    * to it that they read what the ones before them wrote, but it knows
+    * nothing of what was drawn before that mode was on: the first triangle
+    * to read the framebuffer after a draw that did not, read (with GMEM)
+    * pixels of another tile.  Seen on a642l with CoreAnimation, which draws
+    * a label's shadow that way over icons drawn the ordinary way: the first
+    * triangle of each such quad was wrong, the second right.  A CCU colour
+    * flush before the draw mends it, and so does a UCHE invalidate alone;
+    * the first such draw gets both, as a framebuffer barrier would give.
+    * On Adreno 750 (A7XX), emit full CCU/cache barrier before every fb_read.
+    */
+   if (unlikely(emit.fs->fb_read) && (CHIP >= A7XX || !ctx->batch->prev_draw_read_fb))
+      ctx->batch->barrier |= FD6_WAIT_FOR_IDLE | FD6_WAIT_FOR_ME | FD6_FLUSH_CCU_COLOR |
+                             FD6_FLUSH_CACHE | FD6_INVALIDATE_CACHE;
+   ctx->batch->prev_draw_read_fb = emit.fs->fb_read;
+"""

if new_hunk in s:
    print('freedreno-darwin.patch: already updated for A7XX')
else:
    assert old_hunk in s, 'freedreno-darwin.patch: expected fd6_draw.cc hunk not found'
    open(p, 'w').write(s.replace(old_hunk, new_hunk, 1))
    print('freedreno-darwin.patch: A7XX fb_read barrier applied')
