package example;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@SpringBootApplication(proxyBeanMethods = false)
@RestController
public class StockDesk {
    private int available = 8;

    @GetMapping("/stock")
    public synchronized String read() {
        return Integer.toString(available);
    }

    @PostMapping("/take")
    public synchronized ResponseEntity<String> take(@RequestParam("qty") int qty) {
        if (qty < 1) return ResponseEntity.badRequest().build();
        if (qty > available) return ResponseEntity.status(409).build();
        available -= qty;
        return ResponseEntity.ok(read());
    }

    public static void main(String[] args) {
        SpringApplication.run(StockDesk.class, "--server.address=127.0.0.1", "--server.port=8080");
    }
}
