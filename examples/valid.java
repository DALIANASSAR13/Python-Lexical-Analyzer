class Student {
    int[] marks;
    float grade = 85.5;
    public static void main() {
        int age = 20;
        int x = 2+3*4;
        boolean ready = age >= 18 && !(x == 0);
        if (ready) {
            age=age-1;
        } else { age = age + 1; }
        for (int i = 0; i < 3; i = i + 1) {
            marks[i] = x;
        }
        while (age > 0) age = age - 1;
        System.out.println("Hello", marks[0]);
    }
    public int sum(int a, int b) { return a+b; }
}
class Other { Student[] students; }
