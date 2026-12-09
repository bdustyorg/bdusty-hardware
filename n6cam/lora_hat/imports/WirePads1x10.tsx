/**
 * J3: 1x10 wire pads, 2.54 mm pitch (sense hat v2). Plated holes 1.0 mm
 * drill / 1.7 mm pad, the same land as the N6 header holes, so a 22-26 AWG
 * stranded wire or a header pin fits. Pin 1 (square pad) at -X.
 *
 * A custom footprint instead of <pinheader>, and with NO courtyard (like the
 * N6 headers J1/J2): the stock pinheader courtyard is 3.54 mm tall and
 * would claim the whole strip between the pads and the radio module that
 * the strobe FET and its traces need. Nothing is ever plugged into J3 (wires
 * are soldered by hand), so pad-to-pad clearance is the only real limit,
 * and the DRC still checks that.
 */
import type { ChipProps } from "@tscircuit/props"

const PITCH = 2.54
const N = 10

export const WirePads1x10 = (
  props: Omit<ChipProps<Record<string, [string]>>, "footprint"> & {
    labels: readonly string[]
  },
) => {
  const { labels, ...rest } = props
  const pinLabels: Record<string, [string]> = {}
  labels.forEach((l, i) => {
    pinLabels[`pin${i + 1}`] = [l]
  })
  const x0 = (-(N - 1) * PITCH) / 2
  return (
    <chip
      pinLabels={pinLabels}
      footprint={
        <footprint>
          {labels.map((_, i) => (
            <platedhole
              key={i}
              portHints={[`pin${i + 1}`]}
              shape={i === 0 ? "circular_hole_with_rect_pad" : "circle"}
              holeDiameter="1.0mm"
              outerDiameter="1.7mm"
              {...(i === 0 ? { rectPadWidth: "1.7mm", rectPadHeight: "1.7mm" } : {})}
              pcbX={x0 + i * PITCH}
              pcbY={0}
            />
          ))}
        </footprint>
      }
      {...rest}
    />
  )
}
