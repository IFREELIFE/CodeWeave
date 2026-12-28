import example.StockDesk;
import java.net.URI;
import java.net.http.*;
import java.time.Duration;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.web.server.servlet.context.ServletWebServerApplicationContext;

public class Check {
    public static void main(String[] args) throws Exception {
        try (var app = SpringApplication.run(StockDesk.class, "--server.address=127.0.0.1", "--server.port=0");
             var http = HttpClient.newHttpClient()) {
            int port = ((ServletWebServerApplicationContext) app).getWebServer().getPort();
            if (args.length == 1 && args[0].equals("--browser")) {
                System.out.println("PORT " + port);
                System.in.read();
                return;
            }
            String[] paths = {"/index.html", "/app.mjs", "/vue.runtime.esm-browser.prod.js", "/stock",
                              "/take?qty=0", "/take?qty=9", "/take?qty=8", "/stock"};
            int[] codes = {200, 200, 200, 200, 400, 409, 200, 200};
            for (int i = 0; i < paths.length; i++) {
                var req = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + paths[i]))
                                     .timeout(Duration.ofSeconds(5));
                if (paths[i].startsWith("/take")) req.POST(HttpRequest.BodyPublishers.noBody());
                var response = http.send(req.build(), HttpResponse.BodyHandlers.ofString());
                if (response.statusCode() != codes[i] || (i == 3 && !"8".equals(response.body()))
                        || (i >= 6 && !"0".equals(response.body()))) {
                    throw new AssertionError("inventory response " + i);
                }
            }
        }
        System.out.println("PASS Spring Boot + Vue assets and stock contract");
    }
}
