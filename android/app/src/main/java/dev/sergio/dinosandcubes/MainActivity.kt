package dev.sergio.dinosandcubes

import android.app.Activity
import android.opengl.GLSurfaceView
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.widget.Button
import android.widget.FrameLayout
import android.widget.TextView
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.Color
import android.view.ViewGroup
import kotlin.math.*

class MainActivity : Activity() {
    private lateinit var game: GameSurface
    private val handler = Handler(Looper.getMainLooper())
    private val autosave = object : Runnable {
        override fun run() {
            getSharedPreferences("world", MODE_PRIVATE).edit()
                .putFloat("x", game.renderer.playerX).putFloat("z", game.renderer.playerZ)
                .putFloat("yaw", game.renderer.yaw).apply()
            handler.postDelayed(this, 5 * 60 * 1000L)
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.decorView.systemUiVisibility = (View.SYSTEM_UI_FLAG_FULLSCREEN or View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY or View.SYSTEM_UI_FLAG_LAYOUT_STABLE)
        val prefs = getSharedPreferences("world", MODE_PRIVATE)
        game = GameSurface(this)
        game.renderer.playerX = prefs.getFloat("x", 0f)
        game.renderer.playerZ = prefs.getFloat("z", 0f)
        game.renderer.yaw = prefs.getFloat("yaw", 0f)

        val root = FrameLayout(this)
        root.addView(game, FrameLayout.LayoutParams(-1, -1))
        val joystick = Joystick(this) { x, y -> game.renderer.moveX = x; game.renderer.moveY = y }
        val joyParams = FrameLayout.LayoutParams(250, 250, Gravity.BOTTOM or Gravity.START).apply { leftMargin = 28; bottomMargin = 24 }
        root.addView(joystick, joyParams)

        val jump = Button(this).apply {
            text = "SALTAR"
            textSize = 14f
            alpha = 0.88f
            setOnTouchListener { _, event ->
                if (event.action == MotionEvent.ACTION_DOWN) game.renderer.jumpRequested = true
                true
            }
        }
        root.addView(jump, FrameLayout.LayoutParams(150, 90, Gravity.BOTTOM or Gravity.END).apply { rightMargin = 34; bottomMargin = 42 })

        val hint = TextView(this).apply {
            text = "MOVER: joystick     MIRAR: desliza la pantalla     SALTAR"
            setTextColor(Color.WHITE); textSize = 12f
            setShadowLayer(4f, 1f, 1f, Color.BLACK)
        }
        root.addView(hint, FrameLayout.LayoutParams(-2, -2, Gravity.TOP or Gravity.CENTER_HORIZONTAL).apply { topMargin = 12 })
        setContentView(root)
        handler.postDelayed(autosave, 5 * 60 * 1000L)
    }

    override fun onPause() { super.onPause(); game.onPause(); handler.removeCallbacks(autosave); saveNow() }
    override fun onResume() { super.onResume(); game.onResume(); handler.postDelayed(autosave, 5 * 60 * 1000L) }
    private fun saveNow() {
        getSharedPreferences("world", MODE_PRIVATE).edit()
            .putFloat("x", game.renderer.playerX).putFloat("z", game.renderer.playerZ)
            .putFloat("yaw", game.renderer.yaw).apply()
    }
}

private class GameSurface(context: Activity) : GLSurfaceView(context) {
    val renderer = CubeRenderer()
    private var lastX = 0f
    init {
        setEGLContextClientVersion(2)
        setRenderer(renderer)
        renderMode = RENDERMODE_CONTINUOUSLY
    }
    override fun onTouchEvent(event: MotionEvent): Boolean {
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> { lastX = event.x; return true }
            MotionEvent.ACTION_MOVE -> {
                val dx = event.x - lastX
                if (event.pointerCount == 1) renderer.yaw += dx * 0.35f
                lastX = event.x
            }
        }
        return true
    }
}

private class Joystick(context: Activity, val changed: (Float, Float) -> Unit) : View(context) {
    private val base = Paint( Paint.ANTI_ALIAS_FLAG).apply { color = 0x66505050; style = Paint.Style.FILL }
    private val knob = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = 0xCCDDDDDD; style = Paint.Style.FILL }
    private var dx = 0f; private var dy = 0f
    override fun onDraw(c: Canvas) {
        val cx = width/2f; val cy = height/2f
        c.drawCircle(cx, cy, min(width,height)*0.43f, base)
        c.drawCircle(cx+dx*min(width,height)*0.28f, cy+dy*min(width,height)*0.28f, min(width,height)*0.18f, knob)
    }
    override fun onTouchEvent(e: MotionEvent): Boolean {
        val cx=width/2f; val cy=height/2f; val radius=min(width,height)*0.30f
        when(e.actionMasked) {
            MotionEvent.ACTION_DOWN, MotionEvent.ACTION_MOVE -> {
                dx=((e.x-cx)/radius).coerceIn(-1f,1f); dy=((e.y-cy)/radius).coerceIn(-1f,1f)
                changed(dx, -dy); invalidate(); return true
            }
            MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> { dx=0f; dy=0f; changed(0f,0f); invalidate(); return true }
        }
        return true
    }
}

private class CubeRenderer : GLSurfaceView.Renderer {
    @Volatile var moveX=0f
    @Volatile var moveY=0f
    @Volatile var jumpRequested=false
    @Volatile var playerX=0f
    @Volatile var playerZ=0f
    @Volatile var yaw=0f
    private var height=1f
    private var velocityY=0f
    private var grounded=true
    private var program=0
    private var positionHandle=0
    private var colorHandle=0
    private var mvpHandle=0
    private val projection=FloatArray(16)
    private val view=FloatArray(16)
    private val model=FloatArray(16)
    private val mvp=FloatArray(16)
    private val vertices=floatArrayOf(
        -0.5f,-0.5f,0.5f, 0.5f,-0.5f,0.5f, 0.5f,0.5f,0.5f, -0.5f,0.5f,0.5f,
        -0.5f,-0.5f,-0.5f, -0.5f,0.5f,-0.5f, 0.5f,0.5f,-0.5f, 0.5f,-0.5f,-0.5f,
        -0.5f,0.5f,-0.5f, -0.5f,0.5f,0.5f, 0.5f,0.5f,0.5f, 0.5f,0.5f,-0.5f,
        -0.5f,-0.5f,-0.5f, 0.5f,-0.5f,-0.5f, 0.5f,-0.5f,0.5f, -0.5f,-0.5f,0.5f,
        0.5f,-0.5f,-0.5f, 0.5f,0.5f,-0.5f, 0.5f,0.5f,0.5f, 0.5f,-0.5f,0.5f,
        -0.5f,-0.5f,-0.5f, -0.5f,-0.5f,0.5f, -0.5f,0.5f,0.5f, -0.5f,0.5f,-0.5f
    )
    private val indices=shortArrayOf(0,1,2,0,2,3,4,5,6,4,6,7,8,9,10,8,10,11,12,13,14,12,14,15,16,17,18,16,18,19,20,21,22,20,22,23)
    private val buffer=java.nio.ByteBuffer.allocateDirect(vertices.size*4).order(java.nio.ByteOrder.nativeOrder()).asFloatBuffer().apply { put(vertices); position(0) }
    private val ib=java.nio.ByteBuffer.allocateDirect(indices.size*2).order(java.nio.ByteOrder.nativeOrder()).asShortBuffer().apply { put(indices); position(0) }
    override fun onSurfaceCreated(gl: javax.microedition.khronos.opengles.GL10?, config: javax.microedition.khronos.egl.EGLConfig?) {
        android.opengl.GLES20.glClearColor(0.48f,0.72f,0.91f,1f)
        android.opengl.GLES20.glEnable(android.opengl.GLES20.GL_DEPTH_TEST)
        val vs="attribute vec4 aPosition; uniform mat4 uMvp; void main(){ gl_Position=uMvp*aPosition; }"
        val fs="precision mediump float; uniform vec4 uColor; void main(){ gl_FragColor=uColor; }"
        program=android.opengl.GLES20.glCreateProgram()
        val v=shader(android.opengl.GLES20.GL_VERTEX_SHADER,vs); val f=shader(android.opengl.GLES20.GL_FRAGMENT_SHADER,fs)
        android.opengl.GLES20.glAttachShader(program,v); android.opengl.GLES20.glAttachShader(program,f); android.opengl.GLES20.glLinkProgram(program)
        positionHandle=android.opengl.GLES20.glGetAttribLocation(program,"aPosition")
        colorHandle=android.opengl.GLES20.glGetUniformLocation(program,"uColor")
        mvpHandle=android.opengl.GLES20.glGetUniformLocation(program,"uMvp")
    }
    private fun shader(type:Int,src:String):Int { val s=android.opengl.GLES20.glCreateShader(type); android.opengl.GLES20.glShaderSource(s,src); android.opengl.GLES20.glCompileShader(s); return s }
    override fun onSurfaceChanged(gl: javax.microedition.khronos.opengles.GL10?, w:Int,h:Int) {
        android.opengl.GLES20.glViewport(0,0,w,h); height=h.toFloat()
        android.opengl.Matrix.perspectiveM(projection,0,65f,w.toFloat()/h,0.1f,100f)
    }
    override fun onDrawFrame(gl: javax.microedition.khronos.opengles.GL10?) {
        android.opengl.GLES20.glClear(android.opengl.GLES20.GL_COLOR_BUFFER_BIT or android.opengl.GLES20.GL_DEPTH_BUFFER_BIT)
        val dt=1f/60f
        val angle=Math.toRadians(yaw.toDouble())
        val fx=sin(angle).toFloat(); val fz=cos(angle).toFloat()
        playerX += (fx*moveY + fz*moveX)*5f*dt
        playerZ += (fz*moveY - fx*moveX)*5f*dt
        playerX=playerX.coerceIn(-12f,12f); playerZ=playerZ.coerceIn(-12f,12f)
        if(jumpRequested && grounded){ velocityY=6f; grounded=false }; jumpRequested=false
        velocityY-=16f*dt; height+=velocityY*dt
        if(height<1f){height=1f;velocityY=0f;grounded=true}
        val camX=playerX-fx*7f; val camZ=playerZ-fz*7f
        android.opengl.Matrix.setLookAtM(view,0,camX,4.5f+height,camZ,playerX,1f+height,playerZ,0f,1f,0f)
        android.opengl.GLES20.glUseProgram(program)
        drawBox(0f,-0.1f,0f,28f,0.2f,28f,0.25f,0.62f,0.22f)
        // Una superficie continua evita cientos de draw calls en móviles modestos.
        drawBox(playerX,height+0.45f,playerZ,0.65f,0.9f,0.4f,0.12f,0.32f,0.78f)
        drawBox(playerX,height+1.18f,playerZ,0.48f,0.48f,0.48f,0.86f,0.68f,0.52f)
    }
    private fun drawBox(x:Float,y:Float,z:Float,sx:Float,sy:Float,sz:Float,r:Float,g:Float,b:Float) {
        android.opengl.Matrix.setIdentityM(model,0)
        android.opengl.Matrix.translateM(model,0,x,y,z); android.opengl.Matrix.scaleM(model,0,sx,sy,sz)
        android.opengl.Matrix.multiplyMM(mvp,0,view,0,model,0); android.opengl.Matrix.multiplyMM(mvp,0,projection,0,mvp,0)
        android.opengl.GLES20.glUniformMatrix4fv(mvpHandle,1,false,mvp,0)
        android.opengl.GLES20.glUniform4f(colorHandle,r,g,b,1f)
        buffer.position(0); android.opengl.GLES20.glEnableVertexAttribArray(positionHandle)
        android.opengl.GLES20.glVertexAttribPointer(positionHandle,3,android.opengl.GLES20.GL_FLOAT,false,12,buffer)
        android.opengl.GLES20.glDrawElements(android.opengl.GLES20.GL_TRIANGLES,indices.size,android.opengl.GLES20.GL_UNSIGNED_SHORT,ib)
    }
}
