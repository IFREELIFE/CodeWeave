package example.stockdesk

fun main() {
    val start = Inventory()
    check(start.left == 8)
    for (bad in listOf("", "0", "+1", "-1", "1.0", "2147483648", " 1", "1 ")) {
        val attempt = start.edit(bad).dispatch()
        check(attempt.left == 8 && attempt.input == bad && attempt.message == "请输入正整数")
    }
    val after = start.edit("3").dispatch()
    check(start.left == 8 && after.left == 5 && after.input.isEmpty())
    check(after.dispatch().left == 5)
    val blocked = after.edit("6").dispatch()
    check(blocked.left == 5 && blocked.input == "6" && blocked.message == "库存不足")
    val exact = blocked.edit("5").dispatch()
    check(exact.left == 0 && exact.input.isEmpty())
    check(exact.edit("1").dispatch().left == 0)
    println("PASS inventory input, bounds, retry, replay, exact depletion")
}
