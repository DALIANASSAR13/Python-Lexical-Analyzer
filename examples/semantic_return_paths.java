class Student {

    public static void main() {
        int x = 10;
    }

    public int valid1() {
        return 10;
    }

    public int valid2(boolean b) {
        if (b) {
            return 10;
        } else {
            return 20;
        }
    }

    public float valid3() {
        return 10;
    }

    public void valid4() {
        return;
    }

    public int invalid1() {
        return;
    }

    public int invalid2(boolean b) {
        if (b) {
            return 10;
        }
    }

    public boolean invalid3() {
        return 10;
    }

    public int invalid4() {
        int x = 10;
    }
}
