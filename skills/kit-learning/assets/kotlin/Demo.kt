// A small made-up room that passes every check. Prints its trace:
//   kotlinc TraceRecorder.kt Demo.kt -include-runtime -d demo.jar && java -jar demo.jar > trace.json
//   python3 trace_check.py trace.json
// In a game, the engine supplies the numbers that are typed in here.

fun main() {
    fun v(x: Float, y: Float, z: Float) = floatArrayOf(x, y, z)
    val trace = TraceRecorder(ground = 0f)
    val boxes = listOf(
            Triple("floor", "resting", v(-3f, -0.1f, -3f) to v(3f, 0f, 3f)),
            Triple("wall", "resting", v(-3f, 0f, -0.2f) to v(3f, 3f, 0f)),
            Triple("table", "resting", v(-2f, 0f, 1f) to v(-1f, 0.8f, 2f)),
            Triple("cup", "resting", v(-1.6f, 0.8f, 1.4f) to v(-1.5f, 0.9f, 1.5f)),
            Triple("log", "fuel", v(0f, 0f, 0f) to v(0.6f, 0.2f, 0.3f)),
            Triple("fire", "fire", v(0.1f, 0.2f, 0.05f) to v(0.5f, 0.6f, 0.25f)),
            Triple("door", "door", v(2f, 0f, 0f) to v(2.9f, 2f, 0.05f)))
    for ((id, role, box) in boxes) trace.prop(id, role, box.first, box.second)
    trace.prop("lamp", "hanging", v(-1f, 1.8f, 0f), v(-0.8f, 2f, 0.2f), mount = "wall")

    trace.door("door", v(2f, 1f, 0.025f), 0f, 90f)
    trace.doorSwept("door")  // the leaf was tried from 0 to 90 degrees and hit nothing
    trace.flame("fire", v(0.3f, 0.2f, 0.15f), "log", light = v(0.3f, 0.4f, 0.15f))
    trace.character("walker", listOf("left_foot", "right_foot"), mapOf("left_knee" to floatArrayOf(0f, 150f)))

    for (tick in 0..60) {
        val t = tick / 60.0  // physics ticks / tick rate
        val centres = listOf("floor", "wall", "table", "cup", "log", "lamp").associateWith { id ->
            val box = boxes.find { it.first == id }?.third ?: (v(-1f, 1.8f, 0f) to v(-0.8f, 2f, 0.2f))
            FloatArray(3) { (box.first[it] + box.second[it]) / 2 }
        }
        trace.frame(t, centres)
        trace.doorSample("door", t, (45 * (1 - Math.cos(Math.PI * t))).toFloat())  // eased
        val joints = mapOf("left_foot" to v(0.9f, 0f, 1f), "right_foot" to v(1.1f, 0f, 1f),
                "left_knee" to v(0.9f, 0.5f, 1f))
        trace.pose("walker", t, v(1f, 0f, 1f), joints, mapOf("left_knee" to 5f), floatArrayOf(0f, 0f))
    }
    println(trace.toJson())
}
