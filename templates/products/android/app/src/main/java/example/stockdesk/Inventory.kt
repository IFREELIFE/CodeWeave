package example.stockdesk

data class Inventory(val left: Int = 8, val input: String = "", val message: String = "") {
    init { require(left >= 0) }

    fun edit(value: String) = copy(input = value, message = "")

    fun dispatch(): Inventory {
        val count = input.toIntOrNull()
        if (count == null || count <= 0 || input.any { it !in '0'..'9' }) {
            return copy(message = "请输入正整数")
        }
        if (count > left) return copy(message = "库存不足")
        return Inventory(left - count, "", "已出库 ${count} 件")
    }
}
