// Native character color is RGB plus sqrt(max-channel / 20), not straight RGBA.
// Keep this pass before scene lighting/tone mapping; the game owns display transfer.
Texture2D<float4> SkirtColor : register(t75);
Texture2D<float4> BackgroundColor : register(t76);

float3 DecodeNativeColor(float4 packed)
{
    return packed.rgb * max(1.0, 20.0 * packed.a * packed.a);
}

float4 EncodeNativeColor(float3 color)
{
    float peak = max(color.r, max(color.g, color.b));
    return float4(color / max(1.0, peak), sqrt(saturate(peak * 0.05)));
}

#ifndef SKIRT_OPACITY
#define SKIRT_OPACITY 0.825
#endif

#ifdef VERTEX_SHADER
void main(uint vertex : SV_VertexID, out float4 position : SV_Position)
{
    float2 uv = float2((vertex << 1) & 2, vertex & 2);
    position = float4(uv * 2.0 - 1.0, 0.0, 1.0);
}
#endif

#ifdef PIXEL_SHADER
float4 main(float4 position : SV_Position) : SV_Target0
{
    uint2 pixel = uint2(position.xy);
    float4 skirt = SkirtColor.Load(int3(pixel, 0));
    if (skirt.a < 0.0) discard;
    float4 background = BackgroundColor.Load(int3(pixel, 0));
    if (SKIRT_OPACITY <= 0.0) return background;
    if (SKIRT_OPACITY >= 1.0) return skirt;
    return EncodeNativeColor(lerp(DecodeNativeColor(background),
                                 DecodeNativeColor(skirt), SKIRT_OPACITY));
}
#endif
