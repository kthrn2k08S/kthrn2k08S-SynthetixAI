import type { SVGProps } from "react";

type IconProps = SVGProps<SVGSVGElement>;

export function BrandMarkIcon(props: IconProps) {
  return (
    <svg viewBox="0 0 18 18" fill="none" stroke="currentColor" strokeWidth={1.15} aria-hidden="true" {...props}>
      <rect x="2.5" y="2.5" width="13" height="13" rx="1.5" />
      <path d="M9 5V13M5 9H13" />
      <rect x="7" y="7" width="4" height="4" />
    </svg>
  );
}

export function SunGeometricIcon(props: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.15} aria-hidden="true" {...props}>
      <circle cx="8" cy="8" r="3" />
      <path d="M8 1.5V3M8 13V14.5M1.5 8H3M13 8H14.5M3.4 3.4L4.5 4.5M11.5 11.5L12.6 12.6M12.6 3.4L11.5 4.5M4.5 11.5L3.4 12.6" strokeLinecap="round" />
    </svg>
  );
}

export function MoonGeometricIcon(props: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.15} aria-hidden="true" {...props}>
      <path d="M12.8 10.2A5.2 5.2 0 0 1 5.8 3.2 5.2 5.2 0 1 0 12.8 10.2Z" strokeLinejoin="round" />
    </svg>
  );
}

export function PlusGeometricIcon(props: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.15} aria-hidden="true" {...props}>
      <path d="M8 3V13M3 8H13" strokeLinecap="round" />
    </svg>
  );
}

export function HistoryGeometricIcon(props: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.15} aria-hidden="true" {...props}>
      <circle cx="8" cy="8" r="5.5" />
      <path d="M8 4.8V8.2L10.4 9.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function SidebarRailIcon({ collapsed, ...props }: IconProps & { collapsed: boolean }) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.15} aria-hidden="true" {...props}>
      <rect x="2" y="2.5" width="12" height="11" rx="1" />
      <path d="M6 2.5V13.5" />
      {collapsed ? (
        <path d="M8.5 6L10.5 8L8.5 10" strokeLinecap="round" strokeLinejoin="round" />
      ) : (
        <path d="M10.5 6L8.5 8L10.5 10" strokeLinecap="round" strokeLinejoin="round" />
      )}
    </svg>
  );
}

export function CloseGeometricIcon(props: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.15} aria-hidden="true" {...props}>
      <path d="M4 4L12 12M12 4L4 12" strokeLinecap="round" />
    </svg>
  );
}

export function TrashGeometricIcon(props: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.15} aria-hidden="true" {...props}>
      <path d="M2.5 4.5H13.5M6 4.5V2.8H10V4.5M4.2 4.5L4.8 13.2H11.2L11.8 4.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function ChevronGeometricIcon(props: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.15} aria-hidden="true" {...props}>
      <path d="M4 6L8 10L12 6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function ExternalArrowIcon(props: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.15} aria-hidden="true" {...props}>
      <path d="M6.5 3.5H12.5V9.5M12.5 3.5L6.5 9.5M11.5 11.5V13H3V4.5H4.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function AlertGeometricIcon(props: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.15} aria-hidden="true" {...props}>
      <path d="M8 2.4L14 13H2L8 2.4Z" strokeLinejoin="round" />
      <path d="M8 6.5V9.5M8 11.3H8.01" strokeLinecap="round" />
    </svg>
  );
}

export function StatusDotIcon({ filled = false, ...props }: IconProps & { filled?: boolean }) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.15} aria-hidden="true" {...props}>
      <circle cx="8" cy="8" r="5.5" />
      {filled && <circle cx="8" cy="8" r="2.2" fill="currentColor" stroke="none" />}
    </svg>
  );
}

export function CopyGeometricIcon(props: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.15} aria-hidden="true" {...props}>
      <rect x="5.5" y="5.5" width="8" height="8" rx="1" />
      <path d="M10.5 5.5V3.5C10.5 2.9 10.1 2.5 9.5 2.5H3.5C2.9 2.5 2.5 2.9 2.5 3.5V9.5C2.5 10.1 2.9 10.5 3.5 10.5H5.5" />
    </svg>
  );
}

export function DownloadGeometricIcon(props: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.15} aria-hidden="true" {...props}>
      <path d="M8 2.5V10.5M5 7.5L8 10.5L11 7.5M3 13H13" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function DocumentGeometricIcon(props: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.15} aria-hidden="true" {...props}>
      <path d="M4 2.5H10L12.5 5V13.5H4V2.5Z" strokeLinejoin="round" />
      <path d="M6 8H10.5M6 10.5H9.5" strokeLinecap="round" />
    </svg>
  );
}

export function ScaleGeometricIcon(props: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.15} aria-hidden="true" {...props}>
      <path d="M8 2.5V13.5M4 5H12M5 13.5H11" strokeLinecap="round" />
      <path d="M4 5L2.2 9H5.8L4 5ZM12 5L10.2 9H13.8L12 5Z" strokeLinejoin="round" />
    </svg>
  );
}

export function ReplyQuoteIcon(props: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.15} aria-hidden="true" {...props}>
      <path d="M3 4.5V9.5C3 10.3 3.7 11 4.5 11H12.5M10 8.5L12.5 11L10 13.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
