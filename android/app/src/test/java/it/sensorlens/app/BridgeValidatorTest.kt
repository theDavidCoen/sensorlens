package it.sensorlens.app

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class BridgeValidatorTest {
    private fun save(name: String, mime: String, b64: String) =
        """{"id":"1","type":"save","name":"$name","mime":"$mime","b64":"$b64"}"""

    @Test
    fun acceptsSaveAndForcesExtension() {
        val b64 = "eyJhIjoxfQ=="
        val d = BridgeValidator.check(save("sensorlens-corredo-2026-12-16", "application/json", b64), true, false)
        assertTrue(d.ok)
        assertEquals("sensorlens-corredo-2026-12-16.json", d.name)
        assertEquals("application/json", d.mime)
        assertEquals("""{"a":1}""", d.bytes?.toString(Charsets.UTF_8))
    }

    @Test
    fun dotNamesBecomeDefault() {
        val b64 = "e30="
        for (name in listOf(".", "..", "...", "   ", "")) {
            val d = BridgeValidator.check(save(name, "application/json", b64), true, false)
            assertTrue(name, d.ok)
            assertEquals(name, "sensorlens.json", d.name)
        }
    }

    @Test
    fun errorCodes() {
        assertEquals("schema", BridgeValidator.check("nope", true, false).error)
        assertEquals("schema", BridgeValidator.check("""{"id":"1","type":"nope"}""", true, false).error)
        assertEquals("size", BridgeValidator.check("x".repeat(SiteConfig.MESSAGE_CAP + 1), true, false).error)
        assertEquals(
            "mime",
            BridgeValidator.check(save("a", "text/html", "e30="), true, false).error,
        )
        assertEquals(
            "schema",
            BridgeValidator.check(save("a", "application/json", "!!!!"), true, false).error,
        )
        assertEquals("gesture", BridgeValidator.check(save("a", "application/json", "e30="), false, false).error)
        assertEquals("busy", BridgeValidator.check(save("a", "application/json", "e30="), true, true).error)
        val theme = BridgeValidator.check("""{"id":"t","type":"theme","color":"#F4F1FA"}""", false, true)
        assertTrue(theme.ok)
        assertEquals("#F4F1FA", theme.color)
        assertEquals(
            "schema",
            BridgeValidator.check("""{"type":"theme","color":"red"}""", true, false).error,
        )
        val share = BridgeValidator.check("""{"id":"s","type":"share","text":"ciao"}""", true, false)
        assertTrue(share.ok)
        assertEquals("ciao", share.text)
        val read = BridgeValidator.check("""{"id":"r","type":"read"}""", true, false)
        assertTrue(read.ok)
        assertEquals("read", read.type)
        assertEquals("gesture", BridgeValidator.check("""{"id":"r","type":"read"}""", false, false).error)
        assertEquals("busy", BridgeValidator.check("""{"id":"r","type":"read"}""", true, true).error)
    }

    @Test
    fun everyListedMime() {
        val png = "iVBORw0KGgo="
        assertTrue(BridgeValidator.check(save("a", "image/png", png), true, false).ok)
        assertTrue(BridgeValidator.check(save("a", "image/jpeg", png), true, false).ok)
        assertTrue(BridgeValidator.check(save("a", "image/webp", png), true, false).ok)
        assertFalse(BridgeValidator.check(save("a", "image/gif", png), true, false).ok)
    }
}
