class Student {

    int age;
    float grade;
    int[] marks;

    public static void main() {

        int x = 10;
        float y = x + 2.5;

        boolean passed = y > 10;

        String name = "Ali";
        char section = 'A';

        age = 20;
        grade = 95;

        marks[0] = 100;

        int total = sum(10, 20);
        float average = calculate(10.5, 20);

        if (passed && true) {
            age = age + 1;
        } else {
            age = age - 1;
        }

        while (x > 0) {
            x = x - 1;
        }

        for (int i = 0; i < 5; i = i + 1) {
            marks[i] = i;
        }
    }

    public static int sum(int a, int b) {
        return a + b;
    }

    public static float calculate(float a, float b) {
        return (a + b) / 2;
    }

    public boolean isPassed(float score) {
        if (score >= 50) {
            return true;
        } else {
            return false;
        }
    }
}
