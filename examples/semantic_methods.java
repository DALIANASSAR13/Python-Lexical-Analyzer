class Student {

    public static void main() {
        int a = sum(5, 10);
        int b = sum(5);
        int c = sum("Ali", 10);
        int d = sum(2.5, 10);
        boolean e = sum(5, 10);
    }

    public static int sum(int x, int y) {
        return x + y;
    }

    public int wrongReturn() {
        return "Hello";
    }

    public void invalidReturn() {
        return 10;
    }

    public int missingReturn() {
        int x = 10;
    }

    public int partialReturn(boolean b) {
        if (b) {
            return 10;
        }
    }
}
