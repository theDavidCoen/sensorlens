package it.sensorlens.app

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class ShareStateTest {
    @Test
    fun pickResolvesOnce() {
        val s = ShareSession()
        s.launched()
        assertEquals("ok", s.picked())
        assertNull(s.picked())
        assertNull(s.resumed(1_000))
    }

    @Test
    fun dismissAfter500ms() {
        val s = ShareSession()
        s.launched()
        assertNull(s.resumed(1_000))
        assertNull(s.resumed(1_400))
        assertEquals("abort", s.resumed(1_500))
        assertNull(s.resumed(9_000))
    }

    @Test
    fun doubleResumeDoesNotAnswerTwice() {
        val s = ShareSession()
        s.launched()
        assertNull(s.resumed(1_000))
        assertEquals("abort", s.resumed(1_500))
        assertNull(s.resumed(3_000))
        assertNull(s.picked())
    }
}
