// Only the copied palette is edited. The game palette is read-only.
// 6/7 are the front panels (-X/+X), 8/9 the corresponding rear panels.
Buffer<float4> Source : register(t0);
RWBuffer<float4> OutputBones : register(u0);

float3x3 basis(uint b) {
    return float3x3(Source[b*3].xyz, Source[b*3+1].xyz, Source[b*3+2].xyz);
}
float swing(uint b, float3x3 pelvis, float side) {
    float3 down = mul(transpose(pelvis), mul(basis(b), float3(0,-1,0)));
    // Only outward sagittal swing opens a panel. Ignore inward motion, axial twist
    // and lateral motion. The allowance uses the clearance of each rest panel.
    float angle = atan2(side*down.z, max(-down.y, 0.00001));
    if (!isfinite(angle)) return 0;
    float allowance = side > 0 ? 0.115 : 0.32;
    return min(1.08, max(0,angle-allowance)*0.94);
}
// finger pivots begin
static const float3 fingerPivot[15]={
    float3(0.3806886,1.0112171,0.0268846),
    float3(0.3825446,1.001417,0.0344724),
    float3(0.3849869,0.9836218,0.0452521),
    float3(0.4126691,0.9787165,0.0145898),
    float3(0.4245132,0.9506943,0.0124606),
    float3(0.431931,0.9348612,0.0113062),
    float3(0.4125027,0.9769722,-0.0001967),
    float3(0.4271265,0.9497783,-0.0007777),
    float3(0.4359532,0.9343492,-0.0011455),
    float3(0.4104131,0.9769034,-0.0146438),
    float3(0.4258401,0.950684,-0.0124383),
    float3(0.4340003,0.9377612,-0.0114604),
    float3(0.4051213,0.977078,-0.0283353),
    float3(0.4147564,0.955066,-0.0264281),
    float3(0.4198905,0.9438549,-0.0255511)
};
// finger pivots end
[numthreads(64,1,1)]
void main(uint3 id : SV_DispatchThreadID) {
    uint b=id.x, n;
    if (b>=92) return;
    Source.GetDimensions(n);
    float3x3 R=float3x3(1,0,0,0,1,0,0,0,1);
    float3 t=0;
    if (b*3+2<n) {
        R=basis(b);
        t=float3(Source[b*3].w,Source[b*3+1].w,Source[b*3+2].w);
    }
    if (b>=6 && b<=9 && n>110) {
        float3x3 pelvis=basis(23);
        t=float3(Source[69].w,Source[70].w,Source[71].w);
        float side=b<8 ? 1 : -1;
        float a=swing(35+(b&1),pelvis,side);
        float opposite=swing(36-(b&1),pelvis,side);
        float angle=-side*max(a,opposite*0.57);
        float c=cos(angle), s=sin(angle);
        R=mul(pelvis,float3x3(1,0,0, 0,c,-s, 0,s,c));
        float3 hinge=float3(0,1.028,0.042);
        t+=mul(pelvis-R,hinge);
    }
    // Retain each phalanx rotation but shift the flexion centers onto Lily's
    // knuckles. The palm follows the original hand transform with no delay.
    if (((b>=47 && b<=61) || (b>=70 && b<=84)) && n>=264) {
        uint start=b<70 ? 47 : 70;
        uint hand=b<70 ? 64 : 87;
        uint local=b-start;
        t=float3(Source[3*hand].w,Source[3*hand+1].w,Source[3*hand+2].w);
        float3x3 last=basis(hand);
        [unroll] for (uint k=0;k<3;k++) {
            uint index=3*(local/3)+k;
            if (index<=local) {
                float3 pivot=fingerPivot[index];
                if (b<70) pivot.x=-pivot.x;
                float3x3 next=basis(start+index);
                t+=mul(last-next,pivot);
                last=next;
            }
        }
    }
    OutputBones[b*3]=float4(R[0],t.x);
    OutputBones[b*3+1]=float4(R[1],t.y);
    OutputBones[b*3+2]=float4(R[2],t.z);
}
