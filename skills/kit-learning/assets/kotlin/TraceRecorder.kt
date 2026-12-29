// Records what a game does as a trace (version 1) for trace_check.py. Plain Kotlin, no dependencies:
// copy this file into the game and feed it from the engine. Call it from one thread. It has no `package`
// line: add one when copying it into a packaged source set.
//
// Metres, degrees, Y up (a Z-up engine converts before it calls). t is physics ticks / tick rate, never
// wall clock: 60 Hz if possible, never under 10 Hz. ground is the height of the lowest floor.
//
// prop      an axis-aligned world box. role: resting, hanging, flying, door, fire or fuel. mount is the id
//           of what it hangs from, or of the shelf or sofa that carries it. Walls, floor and ceiling are
//           separate boxes, never one room box.
// frame     the box centres, every resting, hanging and fuel prop in every frame
// door      its id is a prop with role door (the box at the closed pose). Angles are relative to closed,
//           lo and hi signed to match the swing. Call doorOverlap for each thing the leaf passes through
//           over its range (not frame or floor contact when closed), then doorSwept to say that the whole
//           range was tried, also when nothing was hit. No door() for a sliding door.
//           A sliding door's prop keeps role door (as resting, drift would read its sliding as a fault),
//           so doors reads NOT TESTED while there is one.
// flame     id is that of its fire prop; fuel is a prop with role fuel (the box of the logs only). A flame
//           without light skips the light check: fire can PASS with no light looked at.
// character root is the body origin, not the hip bone. The two feet are SOLE positions: the lower of the
//           heel and toe contact points, or the foot joint minus its rest height. ground is the floor under
//           each foot, one ray per foot. Do not call pose while the character is lying or a ragdoll.
//
// Nothing is filled in. What was recorded is written, and the trace's "incomplete" marks each check that
// lacks data, so that it can still FAIL but never PASS: a door without doorSwept, a prop that misses a
// frame, a pose without ground (its floor is written as unknown), a limited joint without its angle in
// some pose, or more than 5 % of the time in gaps over 0.1 s.
// A wrong call (unknown id, NaN, time that does not advance) throws IllegalArgumentException, and toJson()
// throws from then on, naming it, so that a caught exception cannot drop a fault from the trace.
// toJson() also throws for a prop box that lies wholly below ground.

class TraceRecorder(private val ground: Float = 0f) {
    private class Prop(val role: String, val min: FloatArray, val max: FloatArray, val mount: String?)
    private class Frame(val t: Double, val centres: Map<String, FloatArray>)
    private class Door(val hinge: FloatArray, val lo: Float, val hi: Float) {
        val samples = mutableListOf<Pair<Double, Float>>()
        val overlaps = mutableListOf<Pair<Float, String>>()
        var swept = false
    }
    private class Flame(val origin: FloatArray, val fuel: String, val light: FloatArray?)
    private class Pose(val t: Double, val root: FloatArray, val joints: Map<String, FloatArray>,
                       val angles: Map<String, Float>, val ground: FloatArray?)
    private class Person(val feet: List<String>, val limits: Map<String, FloatArray>) {
        val poses = mutableListOf<Pose>()
    }

    private val props = LinkedHashMap<String, Prop>()
    private val frames = mutableListOf<Frame>()
    private val doors = LinkedHashMap<String, Door>()
    private val flames = LinkedHashMap<String, Flame>()
    private val characters = LinkedHashMap<String, Person>()

    private var rejected: String? = null

    init { num(ground) }

    private inline fun call(name: String, block: () -> Unit) {
        try {
            block()
        } catch (e: RuntimeException) {
            if (rejected == null) rejected = "$name: ${e.message}"
            throw e
        }
    }

    fun prop(id: String, role: String, min: FloatArray, max: FloatArray, mount: String? = null) = call("prop") {
        newId(id, props)
        require(role in ROLES) { "$id: role must be one of $ROLES" }
        val low = vec(min)
        val high = vec(max)
        require((0..2).all { low[it] <= high[it] }) { "$id: max is below min" }
        props[id] = Prop(role, low, high, mount)
    }

    fun frame(t: Double, centres: Map<String, FloatArray>) = call("frame") {
        later(t, frames.lastOrNull()?.t)
        frames.add(Frame(t, centres.entries.associate { (id, centre) ->
            require(id in props) { "unknown prop $id" }
            id to vec(centre)
        }))
    }

    fun door(id: String, hinge: FloatArray, lo: Float, hi: Float) = call("door") {
        newId(id, doors)
        require(props[id]?.role == "door") { "$id: add a prop with this id and role door first" }
        require(num(lo) <= num(hi)) { "$id: lo is above hi" }
        doors[id] = Door(vec(hinge), lo, hi)
    }

    fun doorSample(id: String, t: Double, deg: Float) = call("doorSample") {
        val door = door(id)
        later(t, door.samples.lastOrNull()?.first)
        // unwrapped: the turn nearest to the sample before, or to closed for the first
        val last = door.samples.lastOrNull()?.second ?: 0f
        door.samples.add(t to num(deg) - 360f * Math.round((deg - last) / 360f))
    }

    fun doorOverlap(id: String, deg: Float, with: String) = call("doorOverlap") {
        require(with.isNotEmpty()) { "$id: name what the door overlaps" }
        door(id).overlaps.add(num(deg) to with)
    }

    /** The door was tried against its surroundings over its whole range. */
    fun doorSwept(id: String) = call("doorSwept") {
        door(id).swept = true
    }

    fun flame(id: String, origin: FloatArray, fuel: String, light: FloatArray? = null) = call("flame") {
        newId(id, flames)
        require(props[fuel]?.role == "fuel") { "$id: no prop $fuel with role fuel" }
        flames[id] = Flame(vec(origin), fuel, light?.let { vec(it) })
    }

    fun character(id: String, feet: List<String>, limits: Map<String, FloatArray>) = call("character") {
        newId(id, characters)
        require(feet.size == 2 && feet[0] != feet[1] && feet.all { it.isNotEmpty() }) { "$id: need 2 feet" }
        characters[id] = Person(feet.toList(), limits.mapValues { vec(it.value, 2) })
    }

    fun pose(id: String, t: Double, root: FloatArray, joints: Map<String, FloatArray>,
             angles: Map<String, Float>, ground: FloatArray? = null) = call("pose") {
        val person = requireNotNull(characters[id]) { "unknown character $id" }
        later(t, person.poses.lastOrNull()?.t)
        require(person.feet.all { it in joints }) { "$id: joints must hold both feet ${person.feet}" }
        person.poses.add(Pose(t, vec(root), joints.mapValues { vec(it.value) },
                angles.mapValues { num(it.value) }, ground?.let { vec(it, 2) }))
    }

    fun toJson(): String {
        rejected?.let { throw IllegalArgumentException("rejected call to $it") }
        props.forEach { (id, p) ->
            require(p.max[1] >= ground - 0.02f) { "$id lies wholly below ground $ground: pass the lowest floor" }
        }
        return json(mapOf("version" to 1, "ground" to ground, "props" to propList(),
                "frames" to frames.map { mapOf("t" to it.t, "props" to it.centres) }, "doors" to doorList(),
                "flames" to flameList(), "characters" to characterList(), "incomplete" to incomplete()))
    }

    private fun propList() = props.map { (id, p) ->
        val out = mutableMapOf<String, Any>("id" to id, "role" to p.role, "min" to p.min, "max" to p.max)
        p.mount?.let {
            require(it in props) { "$id: unknown mount $it" }
            out["mount"] = it
        }
        out
    }

    private fun doorList() = doors.map { (id, d) ->
        mapOf("id" to id, "hinge" to d.hinge, "limit" to listOf(d.lo, d.hi),
                "samples" to d.samples.map { (t, deg) -> mapOf("t" to t, "deg" to deg) },
                "overlaps" to d.overlaps.map { (deg, with) -> mapOf("deg" to deg, "with" to with) })
    }

    // check name: why the recording cannot show that it passes
    private fun incomplete(): Map<String, String> {
        val why = LinkedHashMap<String, MutableList<String>>()
        fun lacks(check: String, reason: String) = why.getOrPut(check) { mutableListOf() }.add(reason)
        if (!dense(frames.map { it.t })) lacks("drift", "frames too far apart")
        props.filter { (id, p) -> p.role in STAYING && !frames.all { id in it.centres } }
                .forEach { lacks("drift", "${it.key} is not in every frame") }
        doors.forEach { (id, d) ->
            if (!d.swept) lacks("doors", "$id has no doorSwept")
            if (!dense(d.samples.map { it.first })) lacks("doors", "$id: samples too far apart")
        }
        characters.forEach { (id, c) ->
            if (!dense(c.poses.map { it.t })) lacks("motion", "$id: poses too far apart")
            if (c.poses.any { it.ground == null }) lacks("motion", "$id has poses without ground")
            c.limits.keys.filter { joint -> !c.poses.all { joint in it.angles } }
                    .forEach { lacks("motion", "$id: $it has no angle in some poses") }
        }
        return why.mapValues { it.value.joinToString("; ") }
    }

    private fun flameList() = flames.map { (id, f) ->
        val out = mutableMapOf<String, Any>("id" to id, "origin" to f.origin, "fuel" to f.fuel)
        f.light?.let { out["light"] = it }
        out
    }

    private fun characterList() = characters.map { (id, c) ->
        mapOf("id" to id, "feet" to c.feet, "limits" to c.limits, "frames" to c.poses.map { p ->
            mapOf("t" to p.t, "root" to p.root, "joints" to p.joints, "angles" to p.angles, "ground" to p.ground)
        })
    }

    private fun door(id: String) = requireNotNull(doors[id]) { "unknown door $id" }

    private companion object {
        const val MAX_INTERVAL = 0.1 + 1e-6
        const val MAX_GAP_SHARE = 0.05
        val STAYING = listOf("resting", "hanging", "fuel")  // the roles that drift checks
        val ROLES = listOf("resting", "hanging", "flying", "door", "fire", "fuel")

        fun newId(id: String, taken: Map<String, *>) =
                require(id.isNotEmpty() && id !in taken) { "empty or duplicate id '$id'" }

        fun num(v: Float): Float {
            require(Math.abs(v) < 1e12f) { "not a finite number: $v" }  // false for NaN too
            return v
        }

        // a copy, because engines reuse their vectors
        fun vec(v: FloatArray, size: Int = 3): FloatArray {
            require(v.size == size) { "expected $size numbers, got ${v.size}" }
            v.forEach { num(it) }
            return v.copyOf()
        }

        fun later(t: Double, last: Double?) =
                require(Math.abs(t) < 1e12 && (last == null || t > last)) { "time $t is not after $last" }

        // At least 10 samples a second, but for a small share of the time (a ragdoll pause).
        fun dense(times: List<Double>): Boolean {
            val long = times.zipWithNext { a, b -> b - a }.filter { it > MAX_INTERVAL }.sum()
            return times.size < 2 || long <= MAX_GAP_SHARE * (times.last() - times.first())
        }

        fun json(v: Any?): String = when (v) {
            null -> "null"
            is Map<*, *> -> v.entries.joinToString(",", "{", "}") { json(it.key) + ":" + json(it.value) }
            is List<*> -> v.joinToString(",", "[", "]") { json(it) }
            is FloatArray -> v.joinToString(",", "[", "]")
            is String -> quote(v)
            is Number -> v.toString()
            else -> error("cannot write $v")
        }

        // ASCII only, so that the console's encoding cannot change an id
        fun quote(s: String): String = buildString {
            append('"')
            for (c in s) {
                if (c == '"' || c == '\\') append('\\').append(c)
                else if (c.code in 0x20..0x7e) append(c)
                else append("\\u").append(c.code.toString(16).padStart(4, '0'))
            }
            append('"')
        }
    }
}
