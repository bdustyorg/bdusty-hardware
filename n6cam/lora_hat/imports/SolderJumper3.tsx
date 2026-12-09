/**
 * 3-pad solder jumper, open by default: pads 0.9 x 1.4 mm at 1.2 mm pitch
 * (0.3 mm gaps, bridged with a blob of solder). Pin 2 is the common pad.
 * Not a placed part: mark it doNotPlace so it stays out of the BOM/CPL.
 */
import type { ChipProps } from "@tscircuit/props"

export const SolderJumper3 = (
  props: Omit<ChipProps<Record<string, [string]>>, "footprint"> & {
    labels: readonly [string, string, string]
  },
) => {
  const { labels, ...rest } = props
  const pinLabels: Record<string, [string]> = {
    pin1: [labels[0]],
    pin2: [labels[1]],
    pin3: [labels[2]],
  }
  return (
    <chip
      pinLabels={pinLabels}
      footprint={
        <footprint>
          <smtpad portHints={["pin1"]} shape="rect" width="0.9mm" height="1.4mm" pcbX={-1.2} pcbY={0} />
          <smtpad portHints={["pin2"]} shape="rect" width="0.9mm" height="1.4mm" pcbX={0} pcbY={0} />
          <smtpad portHints={["pin3"]} shape="rect" width="0.9mm" height="1.4mm" pcbX={1.2} pcbY={0} />
          <courtyardoutline
            outline={[
              { x: -1.85, y: 0.9 },
              { x: 1.85, y: 0.9 },
              { x: 1.85, y: -0.9 },
              { x: -1.85, y: -0.9 },
              { x: -1.85, y: 0.9 },
            ]}
          />
        </footprint>
      }
      {...rest}
    />
  )
}
