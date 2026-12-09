/**
 * Torex XC6206P332MR(-G), 3.3 V LDO, SOT-23, LCSC C5446. Footprint string
 * from `tsci import C5446` (JLC/EasyEDA land, 98 % copper IoU).
 *
 * PIN LABELS ARE FROM THE TOREX DATASHEET (ETR0305, "PIN CONFIGURATION",
 * SOT-23: 1 = VSS, 2 = VOUT, 3 = VIN), NOT from the import: the EasyEDA
 * symbol the import copied names pin 2 "Vin" and pin 3 "Vout". Before an
 * order, confirm in JLC's placement preview that pad 3 (the lone pad) is
 * the VIN pin of the placed part.
 */
import type { ChipProps } from "@tscircuit/props"

const pinLabels = {
  pin1: ["GND"],
  pin2: ["VOUT"],
  pin3: ["VIN"],
} as const

const pinAttributes = {
  pin1: { requiresGround: true },
  pin3: { requiresPower: true },
} as const

export const XC6206P332MR_G = (props: ChipProps<typeof pinLabels>) => {
  return (
    <chip
      pinLabels={pinLabels}
      pinAttributes={pinAttributes}
      supplierPartNumbers={{ jlcpcb: ["C5446"] }}
      manufacturerPartNumber="XC6206P332MR-G"
      footprint="sot23w_p1.23mm_pw0.6mm_pl1.07mm_pin1location(rightside,bottom)"
      cadModel={{
        objUrl: "https://modelcdn.tscircuit.com/easyeda_models/assets/C5446.obj?uuid=cefd4596db214da394d9632b2b88f8f2",
        stepUrl: "https://modelcdn.tscircuit.com/easyeda_models/assets/C5446.step?uuid=cefd4596db214da394d9632b2b88f8f2",
        pcbRotationOffset: 90,
        modelOriginPosition: { x: 0.000012699999956566899, y: 0, z: 0 },
      }}
      {...props}
    />
  )
}
