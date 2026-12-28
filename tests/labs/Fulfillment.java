package sample;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.Arrays;
import java.util.concurrent.TimeUnit;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.web.server.servlet.context.ServletWebServerApplicationContext;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

// Disposable integration fixture. CLI transport to a TCP-disabled private MySQL.
@SpringBootApplication(proxyBeanMethods = false)
@RestController
public class Fulfillment {
    private static String[] client;
    private static String token;

    private static String sql(String query) throws Exception {
        Process child = new ProcessBuilder(client).redirectError(ProcessBuilder.Redirect.DISCARD).start();
        try {
            try (var out = child.getOutputStream()) {
                out.write(query.getBytes(StandardCharsets.US_ASCII));
            }
            if (!child.waitFor(6, TimeUnit.SECONDS) || child.exitValue() != 0)
                throw new IOException("private DB unavailable");
            return new String(child.getInputStream().readAllBytes(), StandardCharsets.US_ASCII).strip();
        } finally {
            if (child.isAlive()) child.destroyForcibly().waitFor();
        }
    }

    @GetMapping(value="/", produces="text/html")
    String html() {
        return "<!doctype html><meta charset=utf-8><main id=app></main><script type=module src=/app.js></script>";
    }

    @GetMapping(value="/app.js", produces="text/javascript")
    byte[] bundle() throws IOException { return Files.readAllBytes(Path.of("bundle.js")); }

    @PostMapping("/order")
    ResponseEntity<String> order(@RequestHeader(value="X-Lab", defaultValue="") String who,
                                 @RequestParam("key") String key, @RequestParam("qty") int qty) throws Exception {
        if (!token.equals(who)) return ResponseEntity.status(403).body("denied");
        if (qty < 1 || !key.matches("[a-zA-Z0-9_-]{1,48}"))
            return ResponseEntity.badRequest().body("invalid");
        // Only bounded ASCII identifiers (encoded as hex) and parsed positive ints enter SQL.
        String id = "0x" + java.util.HexFormat.of().formatHex(key.getBytes(StandardCharsets.US_ASCII));
        String result = sql("""
                START TRANSACTION;
                SELECT n INTO @n FROM units WHERE id=1 FOR UPDATE;
                SET @old=(SELECT qty FROM audit WHERE k=%1$s);
                SET @ok=(@old IS NULL AND @n>=%2$d);
                UPDATE units SET n=n-%2$d WHERE id=1 AND @ok;
                INSERT INTO audit SELECT %1$s,%2$d,n FROM units WHERE id=1 AND @ok;
                SET @result=(SELECT remaining FROM audit WHERE k=%1$s AND qty=%2$d);
                COMMIT;
                SELECT COALESCE(@result,-1);
                """.formatted(id,qty));
        if (result.equals("-1")) return ResponseEntity.status(409).body("conflict");
        int balance = Integer.parseInt(result);
        return ResponseEntity.ok(Integer.toString(balance));
    }

    public static void main(String[] args) throws Exception {
        client = Arrays.copyOf(args, args.length);
        token = System.getenv("LAB_TOKEN");
        if (token == null || token.isBlank()) throw new IllegalArgumentException();
        try (var app = SpringApplication.run(Fulfillment.class, "--server.address=127.0.0.1",
                "--server.port=0", "--spring.main.banner-mode=off", "--spring.jmx.enabled=false",
                "--spring.config.location=optional:classpath:/isolated/")) {
            int port = ((ServletWebServerApplicationContext)app).getWebServer().getPort();
            Files.writeString(Path.of("port.tmp"), Integer.toString(port));
            Files.move(Path.of("port.tmp"), Path.of("port"));
            System.in.read();
        }
    }
}
