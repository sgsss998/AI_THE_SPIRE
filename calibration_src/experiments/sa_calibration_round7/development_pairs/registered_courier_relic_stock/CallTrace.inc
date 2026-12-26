    static RandomXS128 saved;
    static class Recorder extends RandomXS128 {
        final JsonArray calls=new JsonArray();
        @Override public long nextLong() {
            long value=super.nextLong();
            if(calls!=null) {
                JsonArray path=new JsonArray();
                for(StackTraceElement frame:Thread.currentThread().getStackTrace()) {
                    String owner=frame.getClassName();
                    if(owner.startsWith("com.megacrit.cardcrawl.") || owner.startsWith("com.badlogic.gdx.math.")) {
                        path.add(owner.substring(owner.lastIndexOf('.')+1)+"."+frame.getMethodName());
                        if(owner.equals("com.megacrit.cardcrawl.shop.StoreRelic") && frame.getMethodName().equals("purchaseRelic"))break;
                    }
                }
                calls.add(path);
            }
            return value;
        }
    }
    static void startTrace() {
        saved=rng();
        Recorder r=new Recorder();
        r.setState(saved.getState(0),saved.getState(1));
        MathUtils.random=r;
    }
    static void finishTrace() {
        Recorder r=(Recorder)MathUtils.random;
        receipt.add("calls",r.calls);
        saved.setState(r.getState(0),r.getState(1));
        MathUtils.random=saved;
        saved=null;
    }
