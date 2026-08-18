import { classNames } from '@/utils/format'

interface LogoProps {
  className?: string
  iconOnly?: boolean
  size?: 'sm' | 'md' | 'lg'
}

const SIZE_MAP = {
  sm: { icon: 24, text: 'text-base' },
  md: { icon: 30, text: 'text-xl' },
  lg: { icon: 40, text: 'text-2xl' },
}

/**
 * CivicPulse wordmark with an inline pulse/location-pin glyph.
 * Custom-built mark — not affiliated with or copied from any existing brand.
 */
export function Logo({ className, iconOnly = false, size = 'md' }: LogoProps) {
  const { icon, text } = SIZE_MAP[size]
  return (
    <span className={classNames('inline-flex items-center gap-2', className)}>
      <svg
        width={icon}
        height={icon}
        viewBox="0 0 32 32"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        <path
          d="M16 3C10.2 3 5.5 7.7 5.5 13.5c0 8 10.5 15.2 10.5 15.2s10.5-7.2 10.5-15.2C26.5 7.7 21.8 3 16 3Z"
          className="fill-brand-600"
        />
        <path
          d="M8.5 13.5h3.4l1.8-3.8L16.4 16l1.8-3.2h5.3"
          stroke="white"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
      </svg>
      {!iconOnly && (
        <span className={classNames('font-bold tracking-tight text-gray-900 dark:text-white', text)}>
          Civic<span className="text-brand-600">Pulse</span>
        </span>
      )}
    </span>
  )
}
