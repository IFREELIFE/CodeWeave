import java.util.concurrent.Callable;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

final class RequestScope {
    private static final ThreadLocal<String> TENANT = new ThreadLocal<>();

    static <T> T inTenant(String id, Callable<T> action) throws Exception {
        String saved = TENANT.get();
        TENANT.set(id);
        try {
            return action.call();
        } finally {
            if (saved == null) TENANT.remove();
            else TENANT.set(saved);
        }
    }

    static void require(boolean ok, String id) {
        if (!ok) throw new AssertionError("violation/" + id);
        System.out.println("ok/" + id);
    }

    public static void main(String[] args) throws Exception {
        var pool = Executors.newSingleThreadExecutor();
        try {
            var first = pool.submit(() -> inTenant("sales", () -> {
                require("sales".equals(TENANT.get()), "bind");
                var expected = new IllegalStateException("expired");
                try {
                    inTenant("audit", () -> { throw expected; });
                    throw new AssertionError("exception lost");
                } catch (IllegalStateException ex) {
                    require(ex == expected && "sales".equals(TENANT.get()), "restore");
                }
                return Thread.currentThread();
            }));
            Thread worker = first.get(5, TimeUnit.SECONDS);
            var next = pool.submit(() -> Thread.currentThread() == worker && TENANT.get() == null);
            require(next.get(5, TimeUnit.SECONDS), "reuse");
        } finally {
            pool.shutdownNow();
            if (!pool.awaitTermination(5, TimeUnit.SECONDS)) throw new AssertionError("pool still running");
        }
    }
}
