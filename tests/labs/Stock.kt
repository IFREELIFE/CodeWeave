import kotlinx.coroutines.*
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock

class Stock {
    private val lock = Mutex()
    private var left = 5

    suspend fun take(qty: Int): Int = lock.withLock {
        when {
            qty <= 0 -> 400
            qty > left -> 409
            else -> {
                left -= qty
                200
            }
        }
    }

    suspend fun read() = lock.withLock { left }
}

fun main() = runBlocking {
    withTimeout(5_000) {
        val stock = Stock()
        val start = CompletableDeferred<Unit>()
        val waiting = launch(start = CoroutineStart.UNDISPATCHED) {
            start.await()
            stock.take(1)
        }
        waiting.cancelAndJoin()
        val tasks = List(2) { async(Dispatchers.Default) { start.await(); stock.take(4) } }
        start.complete(Unit)
        check(tasks.awaitAll().sorted() == listOf(200, 409))
        check(stock.take(0) == 400 && stock.read() == 1)
        println("""{"left":${stock.read()}}""")
    }
}
