import { useEffect, useSyncExternalStore } from 'react'
import CRM from './crm/crm'
import crmStyles from './crm/crm.css?inline'
import Staff from './staff/staff'
import Storefront from './storefront/storefront'
import { isCrmPath } from './crm/crm-navigation'

const currentRoute = () => window.location.hash.slice(1) || '/'

function subscribe(callback) {
  window.addEventListener('hashchange', callback)
  return () => window.removeEventListener('hashchange', callback)
}

export default function CommerceRouter() {
  const route = useSyncExternalStore(subscribe, currentRoute)
  const [path, search = ''] = route.split('?')
  const crm = isCrmPath(path.replace(/\/+$/, ''))
    || (path === '/' && import.meta.env.MODE === 'demo')
  const staff = path === '/gestion' || path.startsWith('/gestion/')

  useEffect(() => {
    document.title = crm ? 'Mary Detalles CRM' : staff ? 'Gestión · Mary Detalles' : 'Mary Detalles'
    window.scrollTo(0, 0)
  }, [crm, staff, path])

  if (crm) return <><style>{crmStyles}</style><CRM /></>
  if (staff) return <Staff key={path} path={path} />
  return <Storefront path={path} search={search} />
}
