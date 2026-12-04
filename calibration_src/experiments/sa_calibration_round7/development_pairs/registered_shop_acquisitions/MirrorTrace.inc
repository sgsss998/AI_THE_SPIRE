    static long frame,firstFrame;
    static RandomXS128 previous;
    static class Traced extends RandomXS128 {
        final JsonArray calls=new JsonArray();
        @Override public long nextLong() {
            long value=super.nextLong();
            if(calls!=null) {
                JsonArray route=new JsonArray();
                route.add(frame-firstFrame);
                for(StackTraceElement f:Thread.currentThread().getStackTrace()) {
                    String owner=f.getClassName();
                    if(owner.startsWith("com.badlogic.gdx.math.") || owner.startsWith("com.megacrit.cardcrawl.")) {
                        route.add(owner.substring(owner.lastIndexOf('.')+1)+"."+f.getMethodName());
                        if(route.size()==10)break;
                    }
                }
                calls.add(route);
            }
            return value;
        }
    }
    static void startTrace(){
        previous=(RandomXS128)MathUtils.random;
        Traced traced=new Traced();
        traced.setState(previous.getState(0),previous.getState(1));
        MathUtils.random=traced;firstFrame=frame;
    }
    static void finishTrace(){
        Traced traced=(Traced)MathUtils.random;
        record.add("stack_trace",traced.calls);
        previous.setState(traced.getState(0),traced.getState(1));
        MathUtils.random=previous;previous=null;
    }
    @SpirePatch(clz=com.megacrit.cardcrawl.core.CardCrawlGame.class,method="render")
    public static class FrameCount {
        public static void Prefix(){++frame;}
    }
