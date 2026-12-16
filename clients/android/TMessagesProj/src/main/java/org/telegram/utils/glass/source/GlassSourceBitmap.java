package org.telegram.utils.glass.source;

import android.graphics.Bitmap;
import android.graphics.BitmapShader;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Shader;
import android.os.Build;

import androidx.annotation.NonNull;
import androidx.annotation.Nullable;


public final class GlassSourceBitmap implements GlassSourcePaint {
    private final Paint bitmapPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final Matrix bitmapMatrix = new Matrix();
    private @Nullable BitmapShader bitmapShader;
    private @Nullable Bitmap bitmap;

    public GlassSourceBitmap() {
        bitmapPaint.setFilterBitmap(true);
    }

    public void setBitmap(Bitmap bitmap) {
        if (this.bitmap == bitmap) {
            return;
        }

        this.bitmap = bitmap;

        bitmapPaint.setShader(null);
        bitmapShader = null;

        if (bitmap != null) {
            bitmapShader = new BitmapShader(bitmap, Shader.TileMode.CLAMP, Shader.TileMode.CLAMP);
            bitmapPaint.setShader(bitmapShader);
            updateMatrix();
        }
    }

    public void setMatrix(Matrix matrix) {
        bitmapMatrix.set(matrix);
    }

    public Matrix getMatrix() {
        return bitmapMatrix;
    }

    public @Nullable Bitmap getBitmap() {
        return bitmap;
    }


    @Override
    public void applyTo(@NonNull Paint paint, float width, float height, float x, float y, float alpha) {
        if (bitmap == null || bitmap.isRecycled()) {
            paint.setShader(null);
            paint.setColor(Color.TRANSPARENT);
            return;
        }
        final PaintShader shader = paint.getShader() instanceof PaintShader && ((PaintShader) paint.getShader()).bitmap == bitmap
            ? (PaintShader) paint.getShader()
            : new PaintShader(bitmap);
        final float bitmapWidth = bitmap.getWidth(), bitmapHeight = bitmap.getHeight();
        final float scale = Math.max(width / bitmapWidth, height / bitmapHeight);
        shader.localMatrix.setScale(scale, scale);
        shader.localMatrix.postTranslate((width - bitmapWidth * scale) / 2f - x, (height - bitmapHeight * scale) / 2f - y);
        shader.setLocalMatrix(shader.localMatrix);
        paint.setShader(shader);
        paint.setFilterBitmap(true);
        paint.setColor(Color.BLACK);
        paint.setAlpha(GlassSourcePaint.alpha(0xFF, alpha));
    }

    /** The shader of one paint: a paint keeps it while the bitmap stays, so paints never share a matrix. */
    private static final class PaintShader extends BitmapShader {
        final Bitmap bitmap;
        final Matrix localMatrix = new Matrix();

        PaintShader(Bitmap bitmap) {
            super(bitmap, Shader.TileMode.CLAMP, Shader.TileMode.CLAMP);
            this.bitmap = bitmap;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                setFilterMode(BitmapShader.FILTER_MODE_LINEAR);
            }
        }
    }

    private final Matrix matrixForDraw = new Matrix();

    @Override
    public void draw(@NonNull Canvas canvas, float left, float top, float right, float bottom) {
        if (bitmap == null || bitmap.isRecycled() || bitmapShader == null) {
            return;
        }

        matrixForDraw.set(bitmapMatrix);
        matrixForDraw.postTranslate(left, top);
        bitmapShader.setLocalMatrix(bitmapMatrix);

        canvas.drawRect(left, top, right, bottom, bitmapPaint);
    }



    private final Path roundRectPath = new Path();
    private final float[] roundRectRadii = new float[8];

    /**
     * The bitmap in a rounded rect, its own corners (the paint's shader, no clip): e.g. a card of a list over the same
     * picture. The radii are of the top and the bottom corners; alpha is of the whole draw.
     */
    public void drawRoundRect(@NonNull Canvas canvas, @NonNull RectF rect, float topRadius, float bottomRadius, float alpha) {
        if (bitmap == null || bitmap.isRecycled() || bitmapShader == null || alpha <= 0f) {
            return;
        }
        bitmapShader.setLocalMatrix(bitmapMatrix);
        bitmapPaint.setAlpha(Math.round(0xFF * Math.min(1f, alpha)));
        if (topRadius <= 0f && bottomRadius <= 0f) {
            canvas.drawRect(rect, bitmapPaint);
        } else if (topRadius == bottomRadius) {
            canvas.drawRoundRect(rect, topRadius, topRadius, bitmapPaint);
        } else {
            roundRectRadii[0] = roundRectRadii[1] = roundRectRadii[2] = roundRectRadii[3] = topRadius;
            roundRectRadii[4] = roundRectRadii[5] = roundRectRadii[6] = roundRectRadii[7] = bottomRadius;
            roundRectPath.rewind();
            roundRectPath.addRoundRect(rect, roundRectRadii, Path.Direction.CW);
            canvas.drawPath(roundRectPath, bitmapPaint);
        }
        bitmapPaint.setAlpha(0xFF);
    }

    private Bitmap bitmapInternal;

    public Canvas beginRecording(int width, int height) {
        return beginRecording(width, height, 1);
    }

    public Canvas beginRecording(int width, int height, float scale) {
        final int bitmapWidth = Math.round(width / scale);
        final int bitmapHeight = Math.round(width / scale);
        if (bitmapInternal == null || bitmapInternal.isRecycled() || bitmapInternal.getWidth() != bitmapHeight || bitmapInternal.getHeight() != bitmapHeight) {
            bitmapInternal = Bitmap.createBitmap(bitmapWidth, bitmapHeight, Bitmap.Config.ARGB_8888);
        } else {
            bitmapInternal.eraseColor(0);
        }

        final Canvas canvas = new Canvas(bitmapInternal);
        canvas.scale((float) width / bitmapWidth, (float) height / bitmapHeight);
        return canvas;
    }

    public void endRecording() {
        setBitmap(bitmapInternal);
        bitmapInternal = null;
    }

    public boolean inRecording() {
        return bitmapInternal != null;
    }



    /* Utils For Wallpaper */

    private int parentWidth, parentHeight;

    public void setParentSize(int width, int height) {
        if (this.parentWidth != width || this.parentHeight != height) {
            this.parentWidth = width;
            this.parentHeight = height;
            updateMatrix();
        }
    }

    private void updateMatrix() {
        if (bitmap == null) {
            bitmapMatrix.reset();
            return;
        }

        buildCenterCropMatrix(bitmapMatrix,
            bitmap.getWidth(), bitmap.getHeight(),
            parentWidth, parentHeight);
    }

    private static void buildCenterCropMatrix(
            Matrix m,
            int bitmapWidth, int bitmapHeight,
            int parentWidth, int parentHeight
    ) {
        m.reset();

        if (bitmapWidth <= 0 || bitmapHeight <= 0 || parentWidth <= 0 || parentHeight <= 0) {
            return;
        }

        float scale = Math.max(
                (float) parentWidth / (float) bitmapWidth,
                (float) parentHeight / (float) bitmapHeight
        );

        float scaledW = bitmapWidth  * scale;
        float scaledH = bitmapHeight * scale;

        float dx = (parentWidth - scaledW) * 0.5f;
        float dy = (parentHeight - scaledH) * 0.5f;

        m.setScale(scale, scale);
        m.postTranslate(dx, dy + 0);
    }
}
