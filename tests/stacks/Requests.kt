import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.awaitCancellation
import kotlinx.coroutines.cancelAndJoin
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.flow.collectLatest
import kotlinx.coroutines.flow.receiveAsFlow
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.withTimeout

private fun verify(condition: Boolean, id: String) {
    check(condition) { "violation/" + id }
    println("ok/" + id)
}

fun main() = runBlocking {
    withTimeout(5_000) {
        val requests = Channel<String>()
        val ready = CompletableDeferred<Unit>()
        val replaced = CompletableDeferred<Unit>()
        val trace = mutableListOf<String>()
        val active = mutableSetOf<String>()
        val owner = launch {
            requests.receiveAsFlow().collectLatest { key ->
                active.add(key)
                trace += "start:" + key
                if (key == "first") ready.complete(Unit) else replaced.complete(Unit)
                try {
                    awaitCancellation()
                } finally {
                    active.remove(key)
                    trace += "release:" + key
                }
            }
        }
        requests.send("first")
        ready.await()
        verify(trace == listOf("start:first"), "subscribe")
        requests.send("second")
        replaced.await()
        verify(active == setOf("second") && trace == listOf("start:first", "release:first", "start:second"), "replace")
        owner.cancelAndJoin()
        requests.close()
        verify(active.isEmpty() && owner.isCancelled && trace.drop(3) == listOf("release:second"), "teardown")
    }
}
