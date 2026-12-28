import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*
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
        val states = MutableStateFlow(5)
        val seen = mutableListOf<Int>()
        val watching = launch(start = CoroutineStart.UNDISPATCHED) { states.collect { seen.add(it) } }
        states.value = 5
        yield()
        states.value = 1
        yield()
        watching.cancelAndJoin()
        states.value = 0
        check(seen == listOf(5, 1) && states.first() == 0 && states.subscriptionCount.value == 0)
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
