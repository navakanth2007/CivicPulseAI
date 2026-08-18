import {
  AIInsight,
  Complaint,
  ComplaintStatus,
  Department,
  DashboardStatsAdmin,
  DashboardStatsCitizen,
  DashboardStatsOfficer,
  Notification,
  Officer,
  Priority,
  TimelineEvent,
  Ward,
} from '@/types'

const now = Date.now()
const hoursFromNow = (h: number) => new Date(now + h * 3_600_000).toISOString()
const hoursAgo = (h: number) => new Date(now - h * 3_600_000).toISOString()

export const mockDepartments: Department[] = [
  { id: 'dept-roads', name: 'Roads & Infrastructure', openCount: 34, avgResolutionHours: 42, slaPerformancePct: 78 },
  { id: 'dept-sanitation', name: 'Sanitation & Waste', openCount: 51, avgResolutionHours: 18, slaPerformancePct: 88 },
  { id: 'dept-water', name: 'Water Supply', openCount: 22, avgResolutionHours: 30, slaPerformancePct: 81 },
  { id: 'dept-electrical', name: 'Street Lighting & Electrical', openCount: 15, avgResolutionHours: 26, slaPerformancePct: 90 },
  { id: 'dept-parks', name: 'Parks & Public Spaces', openCount: 9, avgResolutionHours: 55, slaPerformancePct: 65 },
]

export const mockWards: Ward[] = [
  { id: 'ward-1', name: 'Ward 1 - Riverside', zone: 'North' },
  { id: 'ward-12', name: 'Ward 12 - Lakeview', zone: 'East' },
  { id: 'ward-7', name: 'Ward 7 - Old Town', zone: 'Central' },
  { id: 'ward-9', name: 'Ward 9 - Greenfield', zone: 'South' },
]

export const mockOfficers: Officer[] = [
  { id: 'off-1', name: 'Officer R. Patel', departmentId: 'dept-roads', activeComplaints: 5, rating: 4.6 },
  { id: 'off-2', name: 'Officer S. Nair', departmentId: 'dept-sanitation', activeComplaints: 8, rating: 4.8 },
  { id: 'off-3', name: 'Officer A. Khan', departmentId: 'dept-water', activeComplaints: 3, rating: 4.4 },
]

export const mockComplaints: Complaint[] = [
  {
    id: 'CP-10234',
    title: 'Large pothole on Main Street near the school crossing',
    description:
      'A deep pothole has formed near the school crossing on Main Street, causing vehicles to swerve dangerously.',
    status: ComplaintStatus.InProgress,
    priority: Priority.Critical,
    category: 'Pothole',
    department: 'Roads & Infrastructure',
    wardId: 'ward-1',
    wardName: 'Ward 1 - Riverside',
    officerId: 'off-1',
    officerName: 'Officer R. Patel',
    location: { lat: 12.9716, lng: 77.5946, address: 'Main St & 4th Ave' },
    photos: ['https://images.unsplash.com/photo-1515162305285-0293e4767cc2?w=600&q=60'],
    aiAnalysis: {
      category: 'Pothole',
      priority: Priority.Critical,
      department: 'Roads & Infrastructure',
      summary: 'Road hazard near a school zone with high pedestrian and vehicle traffic. Recommended for urgent repair.',
      confidence: 0.94,
      isDemo: true,
    },
    slaDueAt: hoursFromNow(2),
    slaBreached: false,
    createdAt: hoursAgo(20),
    updatedAt: hoursAgo(1),
    distanceMeters: 320,
  },
  {
    id: 'CP-10235',
    title: 'Overflowing garbage bins on Lakeview Avenue',
    description: 'Garbage bins have not been collected for over a week and are overflowing onto the sidewalk.',
    status: ComplaintStatus.Assigned,
    priority: Priority.High,
    category: 'Garbage Collection',
    department: 'Sanitation & Waste',
    wardId: 'ward-12',
    wardName: 'Ward 12 - Lakeview',
    officerId: 'off-2',
    officerName: 'Officer S. Nair',
    location: { lat: 12.9352, lng: 77.6146, address: 'Lakeview Ave' },
    photos: ['https://images.unsplash.com/photo-1590496793929-36417d3117de?w=600&q=60'],
    aiAnalysis: {
      category: 'Garbage Collection',
      priority: Priority.High,
      department: 'Sanitation & Waste',
      summary: 'Repeated missed collection reported. Pattern suggests a scheduling gap in this zone.',
      confidence: 0.88,
      isDemo: true,
    },
    slaDueAt: hoursFromNow(6),
    slaBreached: false,
    createdAt: hoursAgo(30),
    updatedAt: hoursAgo(4),
    distanceMeters: 850,
  },
  {
    id: 'CP-10236',
    title: 'Streetlight outage on Cedar Road',
    description: 'Three consecutive streetlights are out, making the stretch very dark at night.',
    status: ComplaintStatus.Reported,
    priority: Priority.Medium,
    category: 'Street Lighting',
    department: 'Street Lighting & Electrical',
    wardId: 'ward-7',
    wardName: 'Ward 7 - Old Town',
    location: { lat: 12.9611, lng: 77.6387, address: 'Cedar Rd' },
    photos: [],
    aiAnalysis: {
      category: 'Street Lighting',
      priority: Priority.Medium,
      department: 'Street Lighting & Electrical',
      summary: 'Multiple adjacent light failures likely indicate a shared circuit fault.',
      confidence: 0.81,
      isDemo: true,
    },
    slaDueAt: hoursFromNow(30),
    slaBreached: false,
    createdAt: hoursAgo(3),
    updatedAt: hoursAgo(3),
    distanceMeters: 1400,
  },
  {
    id: 'CP-10201',
    title: 'Water leakage flooding sidewalk near Greenfield Park',
    description: 'A burst pipe is causing continuous water leakage and flooding the sidewalk.',
    status: ComplaintStatus.Resolved,
    priority: Priority.High,
    category: 'Water Leakage',
    department: 'Water Supply',
    wardId: 'ward-9',
    wardName: 'Ward 9 - Greenfield',
    officerId: 'off-3',
    officerName: 'Officer A. Khan',
    location: { lat: 12.9455, lng: 77.5812, address: 'Greenfield Park Rd' },
    photos: ['https://images.unsplash.com/photo-1580741569654-abbaa0c1a6f7?w=600&q=60'],
    aiAnalysis: {
      category: 'Water Leakage',
      priority: Priority.High,
      department: 'Water Supply',
      summary: 'Active leak with risk of water wastage and pavement damage. Fixed within SLA.',
      confidence: 0.9,
      isDemo: true,
    },
    slaDueAt: hoursAgo(2),
    slaBreached: false,
    createdAt: hoursAgo(72),
    updatedAt: hoursAgo(2),
    distanceMeters: 2100,
  },
  {
    id: 'CP-10190',
    title: 'Broken park bench and damaged fencing',
    description: 'Bench near the children’s play area is broken and fencing is damaged, creating a safety risk.',
    status: ComplaintStatus.CitizenConfirmed,
    priority: Priority.Low,
    category: 'Park Maintenance',
    department: 'Parks & Public Spaces',
    wardId: 'ward-9',
    wardName: 'Ward 9 - Greenfield',
    photos: [],
    aiAnalysis: {
      category: 'Park Maintenance',
      priority: Priority.Low,
      department: 'Parks & Public Spaces',
      summary: 'Low urgency maintenance item, resolved and confirmed by citizen.',
      confidence: 0.76,
      isDemo: true,
    },
    createdAt: hoursAgo(120),
    updatedAt: hoursAgo(10),
    distanceMeters: 3050,
  },
]

export const mockTimeline: Record<string, TimelineEvent[]> = {
  'CP-10234': [
    { id: 't1', status: ComplaintStatus.Reported, label: 'Reported', timestamp: hoursAgo(20), actor: 'You' },
    { id: 't2', status: ComplaintStatus.Assigned, label: 'Assigned', timestamp: hoursAgo(18), actor: 'System', note: 'Assigned to Officer R. Patel' },
    { id: 't3', status: ComplaintStatus.OfficerEnRoute, label: 'Officer on the way', timestamp: hoursAgo(6), actor: 'Officer R. Patel' },
    { id: 't4', status: ComplaintStatus.InProgress, label: 'In Progress', timestamp: hoursAgo(1), actor: 'Officer R. Patel', note: 'Repair crew dispatched' },
  ],
}

export const mockDashboardCitizen: DashboardStatsCitizen = {
  nearbyCount: 12,
  critical: 3,
  inProgress: 5,
  resolved: 4,
}

export const mockDashboardOfficer: DashboardStatsOfficer = {
  criticalToday: 4,
  dueSoon: 6,
  nearby: 9,
  total: 21,
}

export const mockDashboardAdmin: DashboardStatsAdmin = {
  total: 1284,
  open: 342,
  critical: 41,
  inProgress: 158,
  resolved: 942,
  slaRisk: 27,
  byCategory: [
    { category: 'Pothole', count: 210 },
    { category: 'Garbage', count: 340 },
    { category: 'Water Leak', count: 150 },
    { category: 'Street Light', count: 120 },
    { category: 'Park', count: 60 },
    { category: 'Other', count: 90 },
  ],
  resolutionTrend: Array.from({ length: 7 }).map((_, i) => ({
    date: new Date(now - (6 - i) * 86_400_000).toLocaleDateString('en-US', { weekday: 'short' }),
    resolved: 30 + Math.round(Math.sin(i) * 10) + i * 3,
    reported: 40 + Math.round(Math.cos(i) * 8) + i * 2,
  })),
  slaTrend: Array.from({ length: 6 }).map((_, i) => ({
    date: `Week ${i + 1}`,
    onTime: 70 + i * 3,
    breached: 30 - i * 2,
  })),
  departmentComparison: [
    { department: 'Roads', avgHours: 42, slaPct: 78 },
    { department: 'Sanitation', avgHours: 18, slaPct: 88 },
    { department: 'Water', avgHours: 30, slaPct: 81 },
    { department: 'Electrical', avgHours: 26, slaPct: 90 },
    { department: 'Parks', avgHours: 55, slaPct: 65 },
  ],
}

export const mockInsights: AIInsight[] = [
  {
    id: 'ins-1',
    title: 'Garbage complaints increased 28% in Ward 12 this week',
    recommendation: 'Recommend adding an extra collection shift on Lakeview Avenue for the next 2 weeks.',
    severity: Priority.High,
    ward: 'Ward 12 - Lakeview',
    createdAt: hoursAgo(5),
  },
  {
    id: 'ins-2',
    title: 'Pothole reports cluster along the Main Street school corridor',
    recommendation: 'Prioritize a resurfacing crew for Main Street before the school term begins.',
    severity: Priority.Critical,
    ward: 'Ward 1 - Riverside',
    createdAt: hoursAgo(10),
  },
  {
    id: 'ins-3',
    title: 'Streetlight outages are resolving 35% faster than last month',
    recommendation: 'Current electrical crew staffing is effective — no change recommended.',
    severity: Priority.Low,
    ward: 'Ward 7 - Old Town',
    createdAt: hoursAgo(26),
  },
  {
    id: 'ins-4',
    title: 'Water Supply department is trending toward an SLA breach this week',
    recommendation: 'Reassign 2 pending water-leakage tickets to available officers in Ward 9.',
    severity: Priority.Medium,
    ward: 'Ward 9 - Greenfield',
    createdAt: hoursAgo(2),
  },
]

export const mockNotifications: Notification[] = [
  {
    id: 'n1',
    title: 'Your report has been assigned',
    body: 'CP-10234 has been assigned to Officer R. Patel.',
    read: false,
    createdAt: hoursAgo(18),
    complaintId: 'CP-10234',
  },
  {
    id: 'n2',
    title: 'Complaint resolved',
    body: 'CP-10201 has been marked resolved. Let us know if the issue is fixed.',
    read: true,
    createdAt: hoursAgo(2),
    complaintId: 'CP-10201',
  },
]

export function mockAIAnalysisFor(description: string) {
  const lower = description.toLowerCase()
  let category = 'General Complaint'
  let department = 'Roads & Infrastructure'
  let priority: Priority = Priority.Medium

  if (lower.includes('garbage') || lower.includes('trash') || lower.includes('waste')) {
    category = 'Garbage Collection'
    department = 'Sanitation & Waste'
    priority = Priority.High
  } else if (lower.includes('water') || lower.includes('leak') || lower.includes('pipe')) {
    category = 'Water Leakage'
    department = 'Water Supply'
    priority = Priority.High
  } else if (lower.includes('light') || lower.includes('electric')) {
    category = 'Street Lighting'
    department = 'Street Lighting & Electrical'
    priority = Priority.Medium
  } else if (lower.includes('pothole') || lower.includes('road') || lower.includes('crack')) {
    category = 'Pothole'
    department = 'Roads & Infrastructure'
    priority = Priority.Critical
  } else if (lower.includes('park') || lower.includes('bench') || lower.includes('tree')) {
    category = 'Park Maintenance'
    department = 'Parks & Public Spaces'
    priority = Priority.Low
  }

  return {
    category,
    department,
    priority,
    summary: `AI analysis (demo): classified as "${category}" for ${department}, based on the description provided. Priority set to ${priority} pending officer confirmation.`,
    confidence: 0.82,
    isDemo: true,
  }
}
