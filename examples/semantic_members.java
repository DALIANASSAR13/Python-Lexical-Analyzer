class Student {

    int age;
    float grade;

    public int getAge() {
        return age;
    }
}

class School {

    Student student;

    public static void main() {

        int a = student.age;
        float b = student.grade;
        int c = student.getAge();

        int d = student.unknown;
        int e = student.unknownMethod();
        int f = student.getAge(10);

        student.age = "Ali";

        int x = 10;
        int g = x.age;
    }
}
