package example.stockdesk

import org.junit.Test

class InventoryTest {
    @Test fun failurePreservesState() {
        val source = Inventory(2)
        for (value in listOf("", "+1", "0", "-1", "1.0", "2147483648", "3")) {
            val result = source.edit(value).dispatch()
            check(result.left == 2 && result.input == value && result.message.isNotBlank())
        }
    }

    @Test fun replayAfterSuccess() {
        val next = Inventory(2).edit("2").dispatch()
        check(next.left == 0 && next.input.isEmpty())
        check(next.dispatch().left == 0)
    }
}
