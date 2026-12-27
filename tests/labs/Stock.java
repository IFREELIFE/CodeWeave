import java.util.List;
import java.util.concurrent.*;

final class Stock {
    private int balance = 5;

    synchronized int take(int qty) {
        if (qty <= 0) return 400;
        if (qty > balance) return 409;
        balance -= qty;
        return 200;
    }

    public static void main(String[] args) throws Exception {
        Stock item = new Stock();
        ExecutorService pool = Executors.newFixedThreadPool(2);
        try {
            CyclicBarrier start = new CyclicBarrier(2);
            Callable<Integer> claim = () -> {
                start.await(3, TimeUnit.SECONDS);
                return item.take(4);
            };
            Future<Integer> first = pool.submit(claim);
            Future<Integer> second = pool.submit(claim);
            List<Integer> codes = List.of(first.get(5, TimeUnit.SECONDS), second.get(5, TimeUnit.SECONDS));
            if (!codes.containsAll(List.of(200, 409)) || item.take(0) != 400 || item.balance != 1)
                throw new AssertionError(codes);
            System.out.println("{\"left\":" + item.balance + "}");
        } finally {
            pool.shutdownNow();
        }
    }
}
