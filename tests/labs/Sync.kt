import java.net.URI
import java.net.http.*
import java.nio.file.*
import java.time.Duration

// One local owner. Pending operations outlive process restarts.
fun main(args: Array<String>) {
    val record = Path.of("pending")
    if (args.first() == "enqueue") {
        require(!Files.exists(record))
        val key = java.util.UUID.randomUUID().toString()
        val qty = args[1].toInt().also { require(it > 0) }
        val temp = Files.createTempFile(Path.of("."), "op", ".tmp")
        Files.writeString(temp, """{"key":"$key","qty":$qty}""")
        Files.move(temp, record, StandardCopyOption.ATOMIC_MOVE)
        println("pending")
        return
    }
    require(args.first() == "sync")
    val port = args[1].toInt().also { require(it in 1..65535) }
    val request = HttpRequest.newBuilder(URI("http://127.0.0.1:$port/take"))
        .header("Content-Type","application/json")
        .timeout(Duration.ofSeconds(5))
        .POST(HttpRequest.BodyPublishers.ofString(Files.readString(record))).build()
    val response = HttpClient.newHttpClient().use { it.send(request, HttpResponse.BodyHandlers.ofString()) }
    when (response.statusCode()) {
        200 -> {
            check(Regex("""\{"left":\d+}""").matches(response.body()))
            Files.delete(record)
            println("committed")
        }
        409 -> println("needs review")
        else -> println("pending")
    }
}
