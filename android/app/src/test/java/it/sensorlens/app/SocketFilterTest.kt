package it.sensorlens.app

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class SocketFilterTest {
    private fun row(local: String, remote: String, uid: String) =
        "0: $local $remote 01 00000000:00000000 00:00000000 00000000 $uid 0 0 1 0000000000000000 100 0 0 10 0"

    @Test
    fun allowsOnlyTheIpv4LoopbackForms() {
        val uid = "10234"
        val lines = listOf(
            "sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode",
            row("0100007F:1F90", "00000000:0000", uid),
            row("0100007F:1F90", SocketFilter.IPV4, uid),
            row("00000000000000000000000000000000:20FB", SocketFilter.IPV6_MAPPED, uid),
            row("0100007F:0050", "0200A8C0:01BB", "99999"),
        )
        val v = SocketFilter.judge(lines, uid)
        assertTrue(v.reason, v.ok)
        assertEquals(2, v.kept)
    }

    @Test
    fun rejectsForbiddenAddressesAndEmptySample() {
        val uid = "10234"
        val v4 = SocketFilter.judge(listOf(row("0100007F:20FB", "0200A8C0:01BB", uid)), uid)
        assertFalse(v4.ok)
        val v6 = SocketFilter.judge(listOf(row("00000000000000000000000000000000:20FB", SocketFilter.IPV6_LOOPBACK, uid)), uid)
        assertFalse(v6.ok)
        val empty = SocketFilter.judge(emptyList(), uid)
        assertFalse(empty.ok)
        assertEquals("empty sample", empty.reason)
        val other = SocketFilter.judge(listOf(row("0100007F:20FB", SocketFilter.IPV4, "1")), uid)
        assertFalse(other.ok)
        assertEquals("empty sample", other.reason)
    }
}
