import { Suspense, lazy } from 'react'
import { Route, Routes } from 'react-router-dom'
import { ProtectedRoute } from '@/contexts/AuthContext'
import { LoadingState } from '@/components/QueryState'

import Landing from '@/pages/Landing'
import Login from '@/pages/auth/Login'
import NotFound from '@/pages/NotFound'
import NotAuthorized from '@/pages/NotAuthorized'

import { CitizenLayout } from '@/layouts/CitizenLayout'
import { OfficerLayout } from '@/layouts/OfficerLayout'
import { AdminLayout } from '@/layouts/AdminLayout'

// Route-level code splitting keeps the initial bundle small — heavier pages
// (maps via leaflet, charts via recharts) load only when visited.
const CitizenHome = lazy(() => import('@/pages/citizen/Home'))
const ReportIssue = lazy(() => import('@/pages/citizen/ReportIssue'))
const MyReports = lazy(() => import('@/pages/citizen/MyReports'))
const ComplaintDetails = lazy(() => import('@/pages/citizen/ComplaintDetails'))
const NearbyIssues = lazy(() => import('@/pages/citizen/NearbyIssues'))
const Profile = lazy(() => import('@/pages/citizen/Profile'))

const OfficerDashboard = lazy(() => import('@/pages/officer/Dashboard'))
const AssignedIssues = lazy(() => import('@/pages/officer/AssignedIssues'))
const OfficerIssueDetails = lazy(() => import('@/pages/officer/IssueDetails'))

const CommandCenter = lazy(() => import('@/pages/admin/CommandCenter'))
const AdminComplaints = lazy(() => import('@/pages/admin/Complaints'))
const Departments = lazy(() => import('@/pages/admin/Departments'))
const Officers = lazy(() => import('@/pages/admin/Officers'))
const Analytics = lazy(() => import('@/pages/admin/Analytics'))
const AIInsights = lazy(() => import('@/pages/admin/AIInsights'))

const CivicAI = lazy(() => import('@/pages/civicai/CivicAI'))

function Loading() {
  return <LoadingState label="Loading…" />
}

export default function App() {
  return (
    <Suspense fallback={<Loading />}>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<Login />} />
        <Route path="/not-authorized" element={<NotAuthorized />} />

        {/* Citizen */}
        <Route
          path="/citizen"
          element={
            <ProtectedRoute roles={['citizen']}>
              <CitizenLayout />
            </ProtectedRoute>
          }
        >
          <Route index element={<CitizenHome />} />
          <Route path="report" element={<ReportIssue />} />
          <Route path="my-reports" element={<MyReports />} />
          <Route path="reports/:id" element={<ComplaintDetails />} />
          <Route path="nearby" element={<NearbyIssues />} />
          <Route path="civicai" element={<CivicAI />} />
          <Route path="profile" element={<Profile />} />
        </Route>

        {/* Officer */}
        <Route
          path="/officer"
          element={
            <ProtectedRoute roles={['officer']}>
              <OfficerLayout />
            </ProtectedRoute>
          }
        >
          <Route index element={<OfficerDashboard />} />
          <Route path="assigned" element={<AssignedIssues />} />
          <Route path="issues/:id" element={<OfficerIssueDetails />} />
        </Route>

        {/* Admin */}
        <Route
          path="/admin"
          element={
            <ProtectedRoute roles={['admin']}>
              <AdminLayout />
            </ProtectedRoute>
          }
        >
          <Route index element={<CommandCenter />} />
          <Route path="complaints" element={<AdminComplaints />} />
          <Route path="departments" element={<Departments />} />
          <Route path="officers" element={<Officers />} />
          <Route path="analytics" element={<Analytics />} />
          <Route path="ai-insights" element={<AIInsights />} />
        </Route>

        <Route path="*" element={<NotFound />} />
      </Routes>
    </Suspense>
  )
}
