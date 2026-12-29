class Student {

    public static int calculate(int x) {
        return x + 1;
    }

    public static float calculate(float x) {
        return x + 1.5;
    }

    public static int calculate(int x, int y) {
        return x + y;
    }

    public static void main() {

        int a = calculate(10);
        float b = calculate(2.5);
        int c = calculate(5, 10);
        float d = calculate(10);

        int e = calculate(2.5);
        int f = calculate(true);
        int g = calculate();
    }
}