import {
  Droplets,
  Hammer,
  Package,
  Shovel,
  SprayCan,
  Sprout,
  Tractor,
  Trees,
  Truck,
  Wheat,
  Wrench,
} from "lucide-react";

export function SkillIcon({ icon, size = 18 }: { icon: string; size?: number }) {
  switch (icon) {
    case "wheat":
      return <Wheat size={size} aria-hidden="true" />;
    case "sprout":
      return <Sprout size={size} aria-hidden="true" />;
    case "trees":
      return <Trees size={size} aria-hidden="true" />;
    case "tractor":
      return <Tractor size={size} aria-hidden="true" />;
    case "droplets":
      return <Droplets size={size} aria-hidden="true" />;
    case "spray-can":
      return <SprayCan size={size} aria-hidden="true" />;
    case "package":
      return <Package size={size} aria-hidden="true" />;
    case "truck":
      return <Truck size={size} aria-hidden="true" />;
    case "hammer":
      return <Hammer size={size} aria-hidden="true" />;
    case "wrench":
      return <Wrench size={size} aria-hidden="true" />;
    default:
      return <Shovel size={size} aria-hidden="true" />;
  }
}
