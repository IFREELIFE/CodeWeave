package sample;

import java.net.URI;
import java.net.http.*;
import java.time.Duration;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.web.server.servlet.context.ServletWebServerApplicationContext;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@SpringBootApplication(proxyBeanMethods = false)
@RestController
public class StockSpring {
    private int left = 5;

    @PostMapping("/take")
    public synchronized ResponseEntity<String> take(@RequestParam("qty") int qty) {
        if (qty < 1) return ResponseEntity.badRequest().build();
        if (qty > left) return ResponseEntity.status(409).build();
        left -= qty;
        return ResponseEntity.ok(Integer.toString(left));
    }

    public static void main(String[] args) throws Exception {
        try (var app = SpringApplication.run(StockSpring.class, "--server.address=127.0.0.1",
                "--server.port=0", "--spring.main.banner-mode=off", "--spring.jmx.enabled=false",
                "--spring.config.location=optional:classpath:/isolated/")) {
            int port = ((ServletWebServerApplicationContext) app).getWebServer().getPort();
            try (var http = HttpClient.newHttpClient()) {
                String[] queries = {"", "?qty=invalid", "?qty=0", "?qty=4", "?qty=2", "?qty=1"};
                int[] expected = {400, 400, 400, 200, 409, 200};
                for (int i = 0; i < queries.length; i++) {
                    var uri = URI.create("http://127.0.0.1:" + port + "/take" + queries[i]);
                    var request = HttpRequest.newBuilder(uri).timeout(Duration.ofSeconds(6))
                        .POST(HttpRequest.BodyPublishers.noBody()).build();
                    var response = http.send(request, HttpResponse.BodyHandlers.ofString());
                    if (response.statusCode() != expected[i]) throw new AssertionError("status " + i);
                    if (i == 3 && !"1".equals(response.body())) throw new AssertionError("balance");
                    if (i == 5 && !"0".equals(response.body())) throw new AssertionError("rollback");
                }
            }
        }
        System.out.println("PASS Spring Boot 6 HTTP checks");
    }
}
