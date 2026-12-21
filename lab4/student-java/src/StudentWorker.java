import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

final class StudentWorker {
    static int partition(String category, int partitions) {
        return Math.floorMod(category.hashCode(), partitions);
    }

    static void map(Broker.Chunk chunk, int partitions, int level, Broker broker) throws Exception {
        if (level == 1) {
            for (String row : chunk.rows()) {
                ParsedOrder order = parse(row);
                if (order == null) {
                    broker.dlq(row);
                    continue;
                }
                if (!"PAID".equals(order.status)) continue;
                broker.append(partition(order.category, partitions), order.orderId, order.category, order.amount);
            }
        } else {
            Map<String, Long> local = new HashMap<>();
            for (String row : chunk.rows()) {
                ParsedOrder order = parse(row);
                if (order == null) {
                    broker.dlq(row);
                    continue;
                }
                if (!"PAID".equals(order.status)) continue;
                local.merge(order.category, order.amount, Long::sum);
            }
            for (Map.Entry<String, Long> entry : local.entrySet()) {
                String category = entry.getKey();
                String key = chunk.id() + ":" + category;
                broker.append(partition(category, partitions), key, category, entry.getValue());
            }
        }
        broker.ack(chunk.tag());
    }

    static void reduce(int partition, int level, Broker broker) throws Exception {
        Map<String, Long> sums = new HashMap<>();
        Set<String> seen = new HashSet<>();
        int offset = broker.offset(partition);
        while (true) {
            Broker.Batch batch = broker.read(partition, offset, 64);
            if (batch.state() == Broker.State.WAIT) {
                Thread.sleep(5);
                continue;
            }
            if (batch.state() == Broker.State.EOF) break;
            for (Broker.Record rec : batch.records()) {
                if (seen.add(rec.key())) {
                    sums.merge(rec.category(), rec.value(), Long::sum);
                }
                offset = rec.offset() + 1;
            }
            broker.commit(partition, offset);
        }
        for (Map.Entry<String, Long> entry : sums.entrySet()) {
            broker.result(partition, entry.getKey(), entry.getValue());
        }
    }

    private static ParsedOrder parse(String row) {
        String[] fields = row.split(",", -1);
        if (fields.length != 4) return null;
        String orderId = fields[0];
        String category = fields[1];
        String amountText = fields[2];
        String status = fields[3];
        if (orderId.isBlank() || category.isBlank()) return null;
        if (!isAmount(amountText)) return null;
        if (!"PAID".equals(status) && !"PENDING".equals(status) && !"CANCELLED".equals(status)) return null;
        return new ParsedOrder(orderId, category, Long.parseLong(amountText), status);
    }

    private static boolean isAmount(String text) {
        if (text.isEmpty()) return false;
        for (int i = 0; i < text.length(); i++) {
            if (!Character.isDigit(text.charAt(i))) return false;
        }
        try {
            return Long.parseLong(text) >= 0;
        } catch (NumberFormatException overflow) {
            return false;
        }
    }

    private record ParsedOrder(String orderId, String category, long amount, String status) {}
}
