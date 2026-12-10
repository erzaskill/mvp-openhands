import React, { useState, useEffect } from 'react';

interface User {
  id: string;
  skautisPersonId: string;
  email: string;
  displayName: string;
  isAdmin: boolean;
}

interface EventItem {
  id: string;
  name: string;
  startDate: string;
  endDate: string;
  registrationOpensAt: string;
  registrationClosesAt: string;
  programSelectionOpensAt: string;
  programSelectionClosesAt: string;
  capacity: number | null;
  maxGroupSize: number | null;
  openRoles: string[];
  registeredCount: number;
  organizerUserIds?: string[];
}

interface MockPerson {
  personId: string;
  userId?: string;
  firstName: string;
  lastName: string;
  birthDate: string;
  email: string;
  unit: string;
  isAdmin?: boolean;
}

interface Registration {
  id: string;
  eventId: string;
  userId: string;
  code: string;
  roles: string[];
  status: string;
  blockingReasons: string[];
  groupId: string | null;
  ageAtEventStart: number;
  isMinor: boolean;
  visibleCategories: string[];
  data: {
    basic: { firstName: string; lastName: string; birthDate: string };
    contact: { email: string; phone: string };
    health?: { conditions?: string | null; allergies?: string | null; medications?: string | null };
    diet?: { restrictions?: string[]; note?: string | null };
  };
  createdAt: string;
  updatedAt: string;
}

export default function App() {
  const [token, setToken] = useState<string | null>(localStorage.getItem('auth_token'));
  const [user, setUser] = useState<User | null>(null);
  const [mockPersons, setMockPersons] = useState<MockPerson[]>([]);
  const [events, setEvents] = useState<EventItem[]>([]);
  const [selectedEventId, setSelectedEventId] = useState<string | null>(null);
  const [eventDetail, setEventDetail] = useState<EventItem | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const [showCreateModal, setShowCreateModal] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [editingEventId, setEditingEventId] = useState<string | null>(null);

  const [myRegistration, setMyRegistration] = useState<Registration | null>(null);
  const [groups, setGroups] = useState<any[]>([]);
  const [selectedGroupDetail, setSelectedGroupDetail] = useState<any | null>(null);
  const [newGroupName, setNewGroupName] = useState('');
  const [joinCodeInput, setJoinCodeInput] = useState('');
  const [isEditingReg, setIsEditingReg] = useState(false);
  const [regForm, setRegForm] = useState({
    role: 'participant',
    groupCode: '',
    firstName: '',
    lastName: '',
    birthDate: '',
    email: '',
    phone: '',
    conditions: '',
    allergies: '',
    medications: '',
    dietRestrictions: [] as string[],
    dietNote: '',
  });

  const [eventForm, setEventForm] = useState({
    name: '',
    startDate: '',
    endDate: '',
    registrationOpensAt: '',
    registrationClosesAt: '',
    programSelectionOpensAt: '',
    programSelectionClosesAt: '',
    capacity: '100',
    maxGroupSize: '15',
    organizerUserIds: [] as string[],
  });
  const [activeTab, setActiveTab] = useState<'my' | 'programs' | 'schedule' | 'occupancy' | 'admin' | 'exports' | 'audit'>('programs');
  const [exportColumns, setExportColumns] = useState<any[]>([]);
  const [selectedExportColumns, setSelectedExportColumns] = useState<string[]>([]);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [auditTotal, setAuditTotal] = useState(0);
  const [auditPage] = useState(1);
  const [auditActionFilter, setAuditActionFilter] = useState('');
  const [auditActorFilter, setAuditActorFilter] = useState('');
  const [auditTargetFilter, setAuditTargetFilter] = useState('');
  const [adminRegistrations, setAdminRegistrations] = useState<any[]>([]);
  const [adminTotal, setAdminTotal] = useState(0);
  const [adminQuery, setAdminQuery] = useState('');
  const [filterRole, setFilterRole] = useState('');
  const [filterStatus, setFilterStatus] = useState('');
  const [filterGroupId, setFilterGroupId] = useState('');
  const [filterMinorWithoutGroup, setFilterMinorWithoutGroup] = useState(false);
  const [adminPage, setAdminPage] = useState(1);
  const [selectedParticipantDetail, setSelectedParticipantDetail] = useState<any | null>(null);
  const [editingRolesRegId, setEditingRolesRegId] = useState<string | null>(null);
  const [editingRolesList, setEditingRolesList] = useState<string[]>([]);


  const [programs, setPrograms] = useState<any[]>([]);
  const [mySchedule, setMySchedule] = useState<any[]>([]);
  const [programOccupancy, setProgramOccupancy] = useState<any[]>([]);
  const [programSignupsList, setProgramSignupsList] = useState<any[]>([]);
  const [selectedProgramForSignups, setSelectedProgramForSignups] = useState<any | null>(null);
  const [programSort, setProgramSort] = useState('startsAt');
  const [showCreateProgramModal, setShowCreateProgramModal] = useState(false);

  const [editingProgramId, setEditingProgramId] = useState<string | null>(null);
  const [occupancySort, setOccupancySort] = useState('startsAt');
  const [selectedScheduleDetail, setSelectedScheduleDetail] = useState<any | null>(null);

  const [programForm, setProgramForm] = useState({
    name: '',
    description: '',
    startsAt: '',
    endsAt: '',
    location: '',
    capacity: '20',
    availableForRoles: ['participant'] as string[],
  });

  const API_BASE = '/api/v1';

  useEffect(() => {
    fetchMockPersons();
    if (token) {
      fetchMe();
    }
    fetchEvents();
  }, [token]);

  useEffect(() => {
    if (selectedEventId) {
      fetchEventDetail(selectedEventId);
      fetchPrograms(selectedEventId);
      if (token) {
        fetchMyRegistration(selectedEventId);
        fetchGroups(selectedEventId);
        fetchMySchedule(selectedEventId);
        fetchProgramOccupancy(selectedEventId);
      }
    } else {
      setEventDetail(null);
      setMyRegistration(null);
      setGroups([]);
      setSelectedGroupDetail(null);
      setPrograms([]);
      setMySchedule([]);
      setProgramOccupancy([]);
    }
  }, [selectedEventId, token, programSort]);


  useEffect(() => {
    if (programOccupancy.length > 0) {
      let items = [...programOccupancy];
      items.sort((a: any, b: any) => {
        const progA = programs.find((p) => p.id === a.programId);
        const progB = programs.find((p) => p.id === b.programId);
        const timeA = progA?.startsAt || '';
        const timeB = progB?.startsAt || '';
        if (occupancySort === 'startsAt') {
          return timeA.localeCompare(timeB);
        } else if (occupancySort === '-startsAt') {
          return timeB.localeCompare(timeA);
        } else if (occupancySort === 'fillRate') {
          return (a.fillRate - b.fillRate) || timeA.localeCompare(timeB);
        } else if (occupancySort === '-fillRate') {
          return (b.fillRate - a.fillRate) || timeB.localeCompare(timeA);
        }
        return 0;
      });
      setProgramOccupancy(items);
    }
  }, [occupancySort]);

  useEffect(() => {
    if (selectedEventId && activeTab === 'admin') {
      fetchAdminRegistrations(selectedEventId);
    }
  }, [selectedEventId, activeTab, adminQuery, filterRole, filterStatus, filterGroupId, filterMinorWithoutGroup, adminPage]);
  useEffect(() => {
    if (selectedEventId && activeTab === 'exports') {
      fetchExportColumns(selectedEventId);
    }
    if (selectedEventId && activeTab === 'audit') {
      fetchAuditLogs(selectedEventId);
    }
  }, [selectedEventId, activeTab, auditPage, auditActionFilter, auditActorFilter, auditTargetFilter]);

  const fetchExportColumns = async (eventId: string) => {
    if (!token) return;
    try {
      const res = await fetch(`${API_BASE}/events/${eventId}/exports/columns`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setExportColumns(data.items || []);
      } else {
        setExportColumns([]);
      }
    } catch (e) {
      setExportColumns([]);
    }
  };

  const fetchAuditLogs = async (eventId: string) => {
    if (!token) return;
    try {
      let url = `${API_BASE}/events/${eventId}/audit-log?page=${auditPage}&pageSize=20`;
      if (auditActionFilter) url += `&action=${encodeURIComponent(auditActionFilter)}`;
      if (auditActorFilter) url += `&actorUserId=${encodeURIComponent(auditActorFilter)}`;
      if (auditTargetFilter) url += `&targetRegistrationId=${encodeURIComponent(auditTargetFilter)}`;
      const res = await fetch(url, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setAuditLogs(data.items || []);
        setAuditTotal(data.total || 0);
      } else {
        setAuditLogs([]);
        setAuditTotal(0);
      }
    } catch (e) {
      setAuditLogs([]);
      setAuditTotal(0);
    }
  };

  const handleRunExport = async (eventId: string) => {
    if (!token) return;
    if (selectedExportColumns.length === 0) {
      setError('Vyberte alespoň jeden sloupec pro export.');
      return;
    }
    try {
      const filters: any = {};
      if (filterRole) filters.role = [filterRole];
      if (filterStatus) filters.status = filterStatus;
      if (filterGroupId) filters.groupId = filterGroupId;
      if (filterMinorWithoutGroup) filters.minorWithoutGroup = true;
      if (adminQuery) filters.q = adminQuery;

      const res = await fetch(`${API_BASE}/events/${eventId}/exports`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ columns: selectedExportColumns, filters }),
      });
      if (res.ok) {
        const blob = await res.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        const disposition = res.headers.get('Content-Disposition');
        let filename = `export-${eventId}.csv`;
        if (disposition && disposition.includes('filename=')) {
          const match = disposition.match(/filename="(.+?)"/);
          if (match && match[1]) filename = match[1];
        }
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setSuccessMsg('Export byl úspěšně stažen.');
      } else {
        const errData = await res.json().catch(() => ({}));
        setError(errData.detail || 'Export se zdařil s chybou.');
      }
    } catch (e) {
      setError('Chyba při exportu dat.');
    }
  };


  useEffect(() => {
    setAdminPage(1);
    setSelectedParticipantDetail(null);
    setEditingRolesRegId(null);
  }, [selectedEventId, token, activeTab, adminQuery, filterRole, filterStatus, filterGroupId, filterMinorWithoutGroup]);


  const fetchPrograms = async (eventId: string) => {
    try {
      let url = `${API_BASE}/events/${eventId}/programs`;
      const headers: any = {};
      if (token) headers['Authorization'] = `Bearer ${token}`;
      const res = await fetch(url, { headers });
      if (res.ok) {
        const data = await res.json();
        let items = data.items || [];
        items.sort((a: any, b: any) => {
          if (programSort === 'startsAt') {
            return (a.startsAt || '').localeCompare(b.startsAt || '');
          } else if (programSort === '-startsAt') {
            return (b.startsAt || '').localeCompare(a.startsAt || '');
          } else if (programSort === 'fillRate') {
            return (a.fillRate - b.fillRate) || (a.startsAt || '').localeCompare(b.startsAt || '');
          } else if (programSort === '-fillRate') {
            return (b.fillRate - a.fillRate) || (b.startsAt || '').localeCompare(a.startsAt || '');
          }
          return 0;
        });
        setPrograms(items);
      } else {
        setPrograms([]);
      }
    } catch (e) {
      setPrograms([]);
    }
  };

  const fetchMySchedule = async (eventId: string) => {
    if (!token) return;
    try {
      const res = await fetch(`${API_BASE}/events/${eventId}/registrations/me/schedule`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setMySchedule(data.items || []);
      } else {
        setMySchedule([]);
      }
    } catch (e) {
      setMySchedule([]);
    }
  };

  const fetchProgramOccupancy = async (eventId: string) => {
    if (!token) return;
    try {
      const res = await fetch(`${API_BASE}/events/${eventId}/programs/occupancy`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        let items = data.items || [];
        items.sort((a: any, b: any) => {
          const progA = programs.find((p) => p.id === a.programId);
          const progB = programs.find((p) => p.id === b.programId);
          const timeA = progA?.startsAt || '';
          const timeB = progB?.startsAt || '';
          if (occupancySort === 'startsAt') {
            return timeA.localeCompare(timeB);
          } else if (occupancySort === '-startsAt') {
            return timeB.localeCompare(timeA);
          } else if (occupancySort === 'fillRate') {
            return (a.fillRate - b.fillRate) || timeA.localeCompare(timeB);
          } else if (occupancySort === '-fillRate') {
            return (b.fillRate - a.fillRate) || timeB.localeCompare(timeA);
          }
          return 0;
        });
        setProgramOccupancy(items);
      } else {
        setProgramOccupancy([]);
      }
    } catch (e) {
      setProgramOccupancy([]);
    }
  };

  const handleSignupProgram = async (eventId: string, programId: string) => {
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await fetch(`${API_BASE}/events/${eventId}/programs/${programId}/signups`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        setSuccessMsg('Úspěšně přihlášeno na program!');
        fetchPrograms(eventId);
        fetchMySchedule(eventId);
        fetchProgramOccupancy(eventId);
      } else {
        const err = await res.json();
        const msg = err.detail?.detail || err.detail || err.title || 'Chyba při přihlašování na program.';
        setError(typeof msg === 'string' ? msg : JSON.stringify(msg));
      }
    } catch (e) {
      setError('Síťová chyba při přihlašování na program.');
    }
  };

  const handleSignoutProgram = async (eventId: string, programId: string) => {
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await fetch(`${API_BASE}/events/${eventId}/programs/${programId}/signups/me`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        setSuccessMsg('Úspěšně odhlášeno z programu.');
        fetchPrograms(eventId);
        fetchMySchedule(eventId);
        fetchProgramOccupancy(eventId);
      } else {
        const err = await res.json();
        const msg = err.detail?.detail || err.detail || err.title || 'Chyba při odhlašování z programu.';
        setError(typeof msg === 'string' ? msg : JSON.stringify(msg));
      }
    } catch (e) {
      setError('Síťová chyba při odhlašování z programu.');
    }
  };


  const openCreateProgramModal = () => {
    setEditingProgramId(null);
    setProgramForm({
      name: '',
      description: '',
      startsAt: '',
      endsAt: '',
      location: '',
      capacity: '20',
      availableForRoles: ['participant'],
    });
    setShowCreateProgramModal(true);
  };

  const openEditProgramModal = (prog: any) => {
    setEditingProgramId(prog.id);
    setProgramForm({
      name: prog.name || '',
      description: prog.description || '',
      startsAt: prog.startsAt ? prog.startsAt.slice(0, 16) : '',
      endsAt: prog.endsAt ? prog.endsAt.slice(0, 16) : '',
      location: prog.location || '',
      capacity: prog.capacity !== null ? String(prog.capacity) : '20',
      availableForRoles: prog.availableForRoles || ['participant'],
    });
    setShowCreateProgramModal(true);
  };

  const handleSaveProgram = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedEventId) return;
    setError(null);
    setSuccessMsg(null);
    try {
      const url = editingProgramId
        ? `${API_BASE}/events/${selectedEventId}/programs/${editingProgramId}`
        : `${API_BASE}/events/${selectedEventId}/programs`;
      const method = editingProgramId ? 'PATCH' : 'POST';

      const res = await fetch(url, {
        method,
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          name: programForm.name,
          description: programForm.description,
          startsAt: programForm.startsAt ? new Date(programForm.startsAt).toISOString() : programForm.startsAt,
          endsAt: programForm.endsAt ? new Date(programForm.endsAt).toISOString() : programForm.endsAt,
          location: programForm.location,
          capacity: parseInt(programForm.capacity, 10),
          availableForRoles: programForm.availableForRoles,
        }),
      });
      if (res.ok) {
        setSuccessMsg(editingProgramId ? 'Program byl úspěšně upraven.' : 'Program byl úspěšně vytvořen.');
        setShowCreateProgramModal(false);
        setEditingProgramId(null);
        setProgramForm({
          name: '',
          description: '',
          startsAt: '',
          endsAt: '',
          location: '',
          capacity: '20',
          availableForRoles: ['participant'],
        });
        fetchPrograms(selectedEventId);
        fetchProgramOccupancy(selectedEventId);
      } else {
        const err = await res.json();
        const msg = err.detail?.detail || err.detail || err.title || 'Chyba při ukládání programu.';
        setError(typeof msg === 'string' ? msg : JSON.stringify(msg));
      }
    } catch (e) {
      setError('Síťová chyba při ukládání programu.');
    }
  };


  const handleDeleteProgram = async (eventId: string, programId: string) => {
    if (!confirm('Opravdu chcete smazat tento program?')) return;
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await fetch(`${API_BASE}/events/${eventId}/programs/${programId}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.status === 204 || res.ok) {
        setSuccessMsg('Program byl úspěšně smazán.');
        fetchPrograms(eventId);
        fetchProgramOccupancy(eventId);
        fetchMySchedule(eventId);
      } else {
        const err = await res.json();
        const msg = err.detail?.detail || err.detail || err.title || 'Chyba při mazání programu.';
        setError(typeof msg === 'string' ? msg : JSON.stringify(msg));
      }
    } catch (e) {
      setError('Síťová chyba při mazání programu.');
    }
  };

  const fetchProgramSignups = async (eventId: string, programId: string, progObj: any) => {
    try {
      const res = await fetch(`${API_BASE}/events/${eventId}/programs/${programId}/signups`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setProgramSignupsList(data.items || []);
        setSelectedProgramForSignups(progObj);
      } else {
        setProgramSignupsList([]);
        setSelectedProgramForSignups(null);
        const err = await res.json();
        alert(err.detail || 'Nemáte oprávnění zobrazit jmenný seznam (vyžadován pořadatel/admin).');
      }
    } catch (e) {
      setProgramSignupsList([]);
      setSelectedProgramForSignups(null);
    }
  };

  const fetchAdminRegistrations = async (eventId: string) => {
    try {
      let url = `${API_BASE}/events/${eventId}/registrations?page=${adminPage}&pageSize=20`;
      if (adminQuery.trim()) url += `&q=${encodeURIComponent(adminQuery.trim())}`;
      if (filterRole) url += `&role=${filterRole}`;
      if (filterStatus) url += `&status=${filterStatus}`;
      if (filterGroupId) url += `&groupId=${filterGroupId}`;
      if (filterMinorWithoutGroup) url += `&minorWithoutGroup=true`;

      const res = await fetch(url, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setAdminRegistrations(data.items || []);
        setAdminTotal(data.total || 0);
      } else {
        setAdminRegistrations([]);
        setAdminTotal(0);
      }
    } catch (e) {
      setAdminRegistrations([]);
    }
  };

  const handleFetchParticipantDetail = async (eventId: string, regId: string) => {
    try {
      const res = await fetch(`${API_BASE}/events/${eventId}/registrations/${regId}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setSelectedParticipantDetail(data);
      } else {
        const err = await res.json();
        alert(err.detail || 'Chyba při načítání detailu (403 Forbidden)');
      }
    } catch (e) {
      alert('Síťová chyba');
    }
  };

  const handleSaveRoles = async (eventId: string, regId: string) => {
    try {
      const res = await fetch(`${API_BASE}/events/${eventId}/registrations/${regId}/roles`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ roles: editingRolesList }),
      });
      if (res.ok) {
        setSuccessMsg('Role byly úspěšně aktualizovány.');
        setEditingRolesRegId(null);
        fetchAdminRegistrations(eventId);
      } else {
        const err = await res.json();
        setError(err.detail?.detail || err.title || 'Chyba při změně rolí.');
      }
    } catch (e) {
      setError('Síťová chyba.');
    }
  };

  const [currentTime, setCurrentTime] = useState(new Date());

  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentTime(new Date());
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  const isRegistrationOpen = eventDetail ? currentTime <= new Date(eventDetail.registrationClosesAt) : true;

  useEffect(() => {
    if (!isRegistrationOpen) {
      setIsEditingReg(false);
    }
  }, [isRegistrationOpen]);

  const fetchGroups = async (eventId: string) => {
    try {
      const res = await fetch(`${API_BASE}/events/${eventId}/groups`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setGroups(data.items || []);
        if (data.items?.length === 1) {
          fetchGroupDetail(eventId, data.items[0].id);
        } else if (myRegistration?.groupId) {
          const myGroup = data.items.find((g: any) => g.id === myRegistration.groupId);
          if (myGroup) {
            fetchGroupDetail(eventId, myGroup.id);
          } else {
            setSelectedGroupDetail(null);
          }
        } else {
          setSelectedGroupDetail(null);
        }
      }
    } catch (e) {
      setGroups([]);
    }
  };

  const fetchGroupDetail = async (eventId: string, groupId: string) => {
    try {
      const res = await fetch(`${API_BASE}/events/${eventId}/groups/${groupId}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setSelectedGroupDetail(data);
      } else {
        setSelectedGroupDetail(null);
      }
    } catch (e) {
      setSelectedGroupDetail(null);
    }
  };

  const handleCreateGroup = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedEventId || !newGroupName.trim()) return;
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await fetch(`${API_BASE}/events/${selectedEventId}/groups`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ name: newGroupName.trim() }),
      });
      if (res.ok) {
        const data = await res.json();
        setNewGroupName('');
        setSuccessMsg(`Skupina "${data.name}" byla úspěšně založena! Kód: ${data.joinCode}`);
        fetchGroups(selectedEventId);
        fetchMyRegistration(selectedEventId);
        fetchGroupDetail(selectedEventId, data.id);
      } else {
        const err = await res.json();
        setError(err.detail || err.title || 'Chyba při zakládání skupiny.');
      }
    } catch (e) {
      setError('Síťová chyba při zakládání skupiny.');
    }
  };

  const handleJoinGroupByCode = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedEventId || !joinCodeInput.trim()) return;
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await fetch(`${API_BASE}/events/${selectedEventId}/groups/join`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ code: joinCodeInput.trim() }),
      });
      if (res.ok) {
        setJoinCodeInput('');
        setSuccessMsg('Úspěšně připojeno do skupiny!');
        fetchMyRegistration(selectedEventId);
        fetchGroups(selectedEventId);
      } else {
        const err = await res.json();
        setError(err.detail || err.title || 'Chyba při připojování do skupiny.');
      }
    } catch (e) {
      setError('Síťová chyba při připojování do skupiny.');
    }
  };

  const handleRemoveMember = async (groupId: string, regId: string) => {
    if (!selectedEventId || !confirm('Opravdu chcete odebrat člena ze skupiny?')) return;
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await fetch(`${API_BASE}/events/${selectedEventId}/groups/${groupId}/members/${regId}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        setSuccessMsg('Člen byl úspěšně odebrán ze skupiny.');
        fetchGroups(selectedEventId);
        fetchGroupDetail(selectedEventId, groupId);
        fetchMyRegistration(selectedEventId);
      } else {
        const err = await res.json();
        setError(err.detail || err.title || 'Chyba při odebírání člena.');
      }
    } catch (e) {
      setError('Síťová chyba při odebírání člena.');
    }
  };

  const fetchMyRegistration = async (eventId: string) => {
    try {
      const res = await fetch(`${API_BASE}/events/${eventId}/registrations/me`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setMyRegistration(data);
        if (data.data) {
          setRegForm({
            role: data.roles?.[0] || 'participant',
            groupCode: data.groupId || '',
            firstName: data.data.basic?.firstName || '',
            lastName: data.data.basic?.lastName || '',
            birthDate: data.data.basic?.birthDate || '',
            email: data.data.contact?.email || '',
            phone: data.data.contact?.phone || '',
            conditions: data.data.health?.conditions || '',
            allergies: data.data.health?.allergies || '',
            medications: data.data.health?.medications || '',
            dietRestrictions: data.data.diet?.restrictions || [],
            dietNote: data.data.diet?.note || '',
          });
        }
      } else {
        setMyRegistration(null);
        if (user) {
          setRegForm((prev) => ({
            ...prev,
            email: user.email || '',
            firstName: (user as any).firstName || '',
            lastName: (user as any).lastName || '',
            birthDate: (user as any).birthDate || '',
          }));
        }
      }
    } catch (e) {
      setMyRegistration(null);
    }
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedEventId) return;
    setError(null);
    setSuccessMsg(null);
    try {
      const payload = {
        role: regForm.role,
        groupCode: regForm.groupCode.trim() ? regForm.groupCode.trim() : null,
        data: {
          basic: {
            firstName: regForm.firstName,
            lastName: regForm.lastName,
            birthDate: regForm.birthDate,
          },
          contact: {
            email: regForm.email,
            phone: regForm.phone,
          },
          health: {
            conditions: regForm.conditions || null,
            allergies: regForm.allergies || null,
            medications: regForm.medications || null,
          },
          diet: {
            restrictions: regForm.dietRestrictions,
            note: regForm.dietNote || null,
          },
        },
      };

      const res = await fetch(`${API_BASE}/events/${selectedEventId}/registrations`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
      });

      if (res.ok) {
        const data = await res.json();
        setMyRegistration(data);
        setSuccessMsg(`Registrace úspěšně dokončena! Váš unikátní kód: ${data.code}`);
        fetchEvents();
        fetchEventDetail(selectedEventId);
      } else {
        const errData = await res.json();
        setError(errData.detail || errData.title || 'Chyba při registraci.');
      }
    } catch (e) {
      setError('Síťová chyba při registraci.');
    }
  };

  const handlePatchRegistration = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedEventId) return;
    setError(null);
    setSuccessMsg(null);
    try {
      const payload = {
        data: {
          basic: {
            firstName: regForm.firstName,
            lastName: regForm.lastName,
            birthDate: regForm.birthDate,
          },
          contact: {
            email: regForm.email,
            phone: regForm.phone,
          },
          health: {
            conditions: regForm.conditions || null,
            allergies: regForm.allergies || null,
            medications: regForm.medications || null,
          },
          diet: {
            restrictions: regForm.dietRestrictions,
            note: regForm.dietNote || null,
          },
        },
      };

      const res = await fetch(`${API_BASE}/events/${selectedEventId}/registrations/me`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
      });

      if (res.ok) {
        const data = await res.json();
        setMyRegistration(data);
        setIsEditingReg(false);
        setSuccessMsg('Registrace byla úspěšně aktualizována.');
      } else {
        const errData = await res.json();
        setError(errData.detail || errData.title || 'Chyba při úpravě registrace.');
      }
    } catch (e) {
      setError('Síťová chyba při úpravě.');
    }
  };

  const fetchMockPersons = async () => {
    try {
      const res = await fetch(`${API_BASE}/auth/skautis-mock/persons`);
      const data = await res.json();
      if (data.items) {
        setMockPersons(data.items);
      }
    } catch (e) {
      console.error('Failed to fetch mock persons', e);
    }
  };

  const fetchMe = async () => {
    try {
      const res = await fetch(`${API_BASE}/auth/me`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setUser(data.user);
      } else {
        handleLogout();
      }
    } catch (e) {
      handleLogout();
    }
  };

  const fetchEvents = async () => {
    try {
      const res = await fetch(`${API_BASE}/events`);
      const data = await res.json();
      if (data.items) {
        setEvents(data.items);
      }
    } catch (e) {
      console.error('Failed to fetch events', e);
    }
  };

  const fetchEventDetail = async (id: string) => {
    try {
      const headers: Record<string, string> = {};
      if (token) headers['Authorization'] = `Bearer ${token}`;
      const res = await fetch(`${API_BASE}/events/${id}`, { headers });
      if (res.ok) {
        const data = await res.json();
        setEventDetail(data);
      }
    } catch (e) {
      console.error('Failed to fetch event detail', e);
    }
  };

  const handleLogin = async (personId: string) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/auth/skautis-mock/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ personId }),
      });
      if (res.ok) {
        const data = await res.json();
        setToken(data.token);
        setUser(data.user);
        localStorage.setItem('auth_token', data.token);
        setSuccessMsg(`Úspěšně přihlášen jako ${data.user.displayName}`);
      } else {
        setError('Chyba při přihlášení.');
      }
    } catch (e) {
      setError('Síťová chyba při přihlášení.');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    if (token) {
      try {
        await fetch(`${API_BASE}/auth/logout`, {
          method: 'POST',
          headers: { Authorization: `Bearer ${token}` },
        });
      } catch (e) {}
    }
    setToken(null);
    setUser(null);
    localStorage.removeItem('auth_token');
    setSuccessMsg('Byli jste odhlášeni.');
  };

  const openCreateModal = () => {
    setIsEditing(false);
    setEditingEventId(null);
    setEventForm({
      name: '',
      startDate: '',
      endDate: '',
      registrationOpensAt: '',
      registrationClosesAt: '',
      programSelectionOpensAt: '',
      programSelectionClosesAt: '',
      capacity: '100',
      maxGroupSize: '15',
      organizerUserIds: user ? [user?.id] : [],
    });
    setShowCreateModal(true);
  };

  const openEditModal = (ev: EventItem) => {
    setIsEditing(true);
    setEditingEventId(ev.id);
    setEventForm({
      name: ev.name,
      startDate: ev.startDate || '',
      endDate: ev.endDate || '',
      registrationOpensAt: ev.registrationOpensAt ? ev.registrationOpensAt.slice(0, 16) : '',
      registrationClosesAt: ev.registrationClosesAt ? ev.registrationClosesAt.slice(0, 16) : '',
      programSelectionOpensAt: ev.programSelectionOpensAt ? ev.programSelectionOpensAt.slice(0, 16) : '',
      programSelectionClosesAt: ev.programSelectionClosesAt ? ev.programSelectionClosesAt.slice(0, 16) : '',
      capacity: ev.capacity !== null ? String(ev.capacity) : '',
      maxGroupSize: ev.maxGroupSize !== null ? String(ev.maxGroupSize) : '',
      organizerUserIds: ev.organizerUserIds || [],
    });
    setShowCreateModal(true);
  };

  const handleSaveEvent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return;
    setError(null);
    setSuccessMsg(null);

    if (eventForm.organizerUserIds.length === 0) {
      setError('Musíte vybrat alespoň jednoho pořadatele.');
      return;
    }

    try {
      const payload = {
        name: eventForm.name,
        startDate: eventForm.startDate,
        endDate: eventForm.endDate,
        registrationOpensAt: eventForm.registrationOpensAt ? new Date(eventForm.registrationOpensAt).toISOString() : new Date().toISOString(),
        registrationClosesAt: eventForm.registrationClosesAt ? new Date(eventForm.registrationClosesAt).toISOString() : new Date().toISOString(),
        programSelectionOpensAt: eventForm.programSelectionOpensAt ? new Date(eventForm.programSelectionOpensAt).toISOString() : new Date().toISOString(),
        programSelectionClosesAt: eventForm.programSelectionClosesAt ? new Date(eventForm.programSelectionClosesAt).toISOString() : new Date().toISOString(),
        capacity: eventForm.capacity ? parseInt(eventForm.capacity, 10) : null,
        maxGroupSize: eventForm.maxGroupSize ? parseInt(eventForm.maxGroupSize, 10) : null,
        openRoles: ['participant', 'group_leader'],
        organizerUserIds: eventForm.organizerUserIds,
      };

      let res;
      if (isEditing && editingEventId) {
        res = await fetch(`${API_BASE}/events/${editingEventId}`, {
          method: 'PATCH',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify(payload),
        });
      } else {
        res = await fetch(`${API_BASE}/events`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify(payload),
        });
      }

      if (res.ok) {
        setSuccessMsg(isEditing ? 'Akce byla úspěšně upravena.' : 'Akce byla úspěšně založena.');
        setShowCreateModal(false);
        fetchEvents();
        if (selectedEventId) {
          fetchEventDetail(selectedEventId);
        }
      } else {
        const errData = await res.json();
        setError(errData.detail || 'Chyba při ukládání akce.');
      }
    } catch (e) {
      setError('Síťová chyba.');
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 text-slate-900">
      <header className="bg-emerald-800 text-white shadow-md">
        <div className="max-w-6xl mx-auto px-4 py-4 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2 cursor-pointer" onClick={() => { setSelectedEventId(null); }}>
            <span className="text-2xl font-bold">⚜️</span>
            <h1 className="text-lg font-semibold">Registrační systém akcí – Junák</h1>
          </div>
          <div className="flex items-center gap-4 text-sm">
            {user ? (
              <div className="flex items-center gap-3">
                <span className="bg-emerald-700 px-3 py-1 rounded-full font-medium">
                  {user.displayName} {user?.isAdmin && '(Admin)'}
                </span>
                <button
                  onClick={handleLogout}
                  className="bg-emerald-900 hover:bg-emerald-950 text-white px-3 py-1.5 rounded transition font-medium"
                >
                  Odhlásit se
                </button>
              </div>
            ) : (
              <span className="opacity-90">Nepřihlášen (Simulace SkautIS)</span>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-6xl w-full mx-auto px-4 py-8">
        {successMsg && (
          <div className="mb-4 p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-lg text-sm">
            {successMsg}
          </div>
        )}
        {error && (
          <div className="mb-4 p-4 bg-rose-50 border border-rose-200 text-rose-800 rounded-lg text-sm">
            {error}
          </div>
        )}

        <div className="space-y-6">
          {!user && (
            <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm mb-6">
              <h2 className="text-xl font-bold mb-2 text-slate-800">Přihlášení přes SkautIS (simulace)</h2>
              <p className="text-slate-600 mb-4 text-sm">
                Vyberte testovací osobu ze seznamu pro přihlášení do systému (US-F1.1). Akce a veřejné programy si můžete prohlédnout i bez přihlášení (US-F7.2).
              </p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 max-h-60 overflow-y-auto">
                {mockPersons.map((p) => (
                  <div
                    key={p.personId}
                    className="flex items-center justify-between p-3 rounded-lg border border-slate-200 hover:border-emerald-500 hover:bg-emerald-50/30 transition bg-slate-50"
                  >
                    <div>
                      <div className="font-semibold text-slate-800 text-xs">
                        {p.firstName} {p.lastName} {p.isAdmin && <span className="bg-amber-100 text-amber-800 px-1.5 py-0.5 rounded ml-1 text-[10px]">Admin</span>}
                      </div>
                      <div className="text-[11px] text-slate-500">{p.unit}</div>
                    </div>
                    <button
                      onClick={() => handleLogin(p.personId)}
                      disabled={loading}
                      className="bg-emerald-700 hover:bg-emerald-800 text-white px-3 py-1.5 rounded text-xs font-medium transition shadow-sm"
                    >
                      Přihlásit
                    </button>
                  </div>
                ))}
              </div>
            </section>
          )}

          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <h2 className="text-2xl font-bold text-slate-800">Seznam akcí</h2>
              {user?.isAdmin && (
                <button
                  onClick={openCreateModal}
                  className="bg-emerald-700 hover:bg-emerald-800 text-white px-4 py-2 rounded-lg text-sm font-medium transition shadow-sm"
                >
                  + Založit novou akci (Admin)
                </button>
              )}
            </div>

            {selectedEventId && eventDetail ? (
              <div className="bg-white rounded-xl border border-slate-200 p-6 md:p-8 shadow-sm">
                <div className="flex items-center justify-between mb-4">
                  <button
                    onClick={() => setSelectedEventId(null)}
                    className="text-emerald-700 hover:underline text-sm font-medium inline-block"
                  >
                    ← Zpět na seznam akcí
                  </button>
                  {user?.isAdmin && (
                    <button
                      onClick={() => openEditModal(eventDetail)}
                      className="bg-slate-800 hover:bg-slate-900 text-white px-4 py-1.5 rounded-lg text-xs font-medium transition"
                    >
                      Upravit akci / pořadatele (US-F8.1, F2.3)
                    </button>
                  )}
                </div>
                <h3 className="text-2xl font-bold text-slate-800 mb-2">{eventDetail.name}</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm text-slate-600 mb-6">
                  <div>
                    <span className="font-semibold text-slate-700">Termín konání:</span> {eventDetail.startDate} až {eventDetail.endDate}
                  </div>
                  <div>
                    <span className="font-semibold text-slate-700">Registrace otevřena:</span> {new Date(eventDetail.registrationOpensAt).toLocaleString('cs-CZ')}
                  </div>
                  <div>
                    <span className="font-semibold text-slate-700">Kapacita:</span> {eventDetail.capacity ? `${eventDetail.registeredCount} / ${eventDetail.capacity} přihlášeno` : 'Neomezeno'}
                  </div>
                  <div>
                    <span className="font-semibold text-slate-700">Max. velikost skupiny:</span> {eventDetail.maxGroupSize || 'Neomezeno'}
                  </div>
                  {eventDetail.organizerUserIds && (
                    <div className="col-span-2">
                      <span className="font-semibold text-slate-700">ID pořadatelů (organizerUserIds UUID):</span> {eventDetail.organizerUserIds.join(', ')}
                    </div>
                  )}
                </div>
                <div className="p-4 bg-slate-50 rounded-lg border border-slate-200 text-sm text-slate-700 mb-6">
                  <p className="font-semibold mb-1">Informace k řezu SLICE-1 & SLICE-2:</p>
                  <p>Infrastruktura, autentizace, správa akcí, registrace jednotlivce, 4 kategorie údajů, unikátní 8místný kód a úprava údajů jsou plně aktivní.</p>
                </div>

                {/* SLICE-5 & SLICE-4 Tabs */}
                <div className="flex flex-wrap border-b border-slate-200 mb-6 gap-2">
                  <button
                    onClick={() => setActiveTab('programs')}
                    className={`px-4 py-2.5 font-medium text-sm border-b-2 transition ${activeTab === 'programs' ? 'border-emerald-700 text-emerald-800' : 'border-transparent text-slate-600 hover:text-slate-800'}`}
                  >
                    Programy (US-F7.1, F7.2)
                  </button>
                  {token && (
                    <button
                      onClick={() => setActiveTab('schedule')}
                      className={`px-4 py-2.5 font-medium text-sm border-b-2 transition ${activeTab === 'schedule' ? 'border-emerald-700 text-emerald-800' : 'border-transparent text-slate-600 hover:text-slate-800'}`}
                    >
                      Můj harmonogram (US-F7.5)
                    </button>
                  )}
                  <button
                    onClick={() => setActiveTab('occupancy')}
                    className={`px-4 py-2.5 font-medium text-sm border-b-2 transition ${activeTab === 'occupancy' ? 'border-emerald-700 text-emerald-800' : 'border-transparent text-slate-600 hover:text-slate-800'}`}
                  >
                    Obsazenost & Tým (US-F7.6)
                  </button>
                  {token && (
                    <button
                      onClick={() => setActiveTab('my')}
                      className={`px-4 py-2.5 font-medium text-sm border-b-2 transition ${activeTab === 'my' ? 'border-emerald-700 text-emerald-800' : 'border-transparent text-slate-600 hover:text-slate-800'}`}
                    >
                      Moje registrace & Skupina (SLICE-2 & 3)
                    </button>
                  )}
                  {(user?.isAdmin || (eventDetail && eventDetail.organizerUserIds?.includes(user?.id || '')) || myRegistration?.roles?.includes('medic')) && (
                    <button
                      onClick={() => setActiveTab('admin')}
                      className={`px-4 py-2.5 font-medium text-sm border-b-2 transition ${activeTab === 'admin' ? 'border-emerald-700 text-emerald-800' : 'border-transparent text-slate-600 hover:text-slate-800'}`}
                    >
                      Přehled účastníků & Správa rolí (SLICE-4)
                    </button>
                  )}
                  {(user?.isAdmin || (eventDetail && eventDetail.organizerUserIds?.includes(user?.id || '')) || myRegistration?.roles?.includes('medic')) && (
                    <button
                      onClick={() => setActiveTab('exports')}
                      className={`px-4 py-2.5 font-medium text-sm border-b-2 transition ${activeTab === 'exports' ? 'border-emerald-700 text-emerald-800' : 'border-transparent text-slate-600 hover:text-slate-800'}`}
                    >
                      Export dat (US-F8.4)
                    </button>
                  )}
                  {(user?.isAdmin || (eventDetail && eventDetail.organizerUserIds?.includes(user?.id || ''))) && (
                    <button
                      onClick={() => setActiveTab('audit')}
                      className={`px-4 py-2.5 font-medium text-sm border-b-2 transition ${activeTab === 'audit' ? 'border-emerald-700 text-emerald-800' : 'border-transparent text-slate-600 hover:text-slate-800'}`}
                    >
                      Historie operací / Audit Log (US-F9.2)
                    </button>
                  )}
                </div>

                {/* Programs Tab View (US-F7.1, F7.2, F7.4) */}
                {activeTab === 'programs' && (
                  <div className="space-y-6 mb-6">
                    <div className="flex flex-wrap items-center justify-between gap-4 bg-slate-50 border border-slate-200 rounded-xl p-4">
                      <div className="flex items-center gap-3">
                        <label className="text-sm font-semibold text-slate-700">Řazení programů:</label>
                        <select
                          value={programSort}
                          onChange={(e) => setProgramSort(e.target.value)}
                          className="border border-slate-300 rounded px-3 py-1.5 text-sm bg-white"
                        >
                          <option value="startsAt">Začátek (od nejbližšího)</option>
                          <option value="-startsAt">Začátek (od nejpozdějšího)</option>
                          <option value="fillRate">Zaplněnost (od nejméně zaplněných)</option>
                          <option value="-fillRate">Zaplněnost (od nejvíce zaplněných)</option>
                        </select>
                      </div>
                      {token && (user?.isAdmin || (eventDetail && eventDetail.organizerUserIds?.includes(user?.id || '')) || myRegistration?.roles?.includes('program_team')) && (
                        <button
                          onClick={openCreateProgramModal}
                          className="bg-emerald-700 hover:bg-emerald-800 text-white px-4 py-2 rounded-lg text-sm font-medium transition shadow-sm"
                        >
                          + Založit nový program (US-F7.3)
                        </button>
                      )}
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      {programs.length === 0 ? (
                        <div className="col-span-2 text-center py-8 text-slate-500 bg-slate-50 rounded-xl border border-slate-200">
                          Zatím nejsou k dispozici žádné programy.
                        </div>
                      ) : (
                        programs.map((prog) => {
                          const isSignedUp = mySchedule.some((s) => s.programId === prog.id);
                          return (
                            <div key={prog.id} className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm flex flex-col justify-between hover:border-emerald-400 transition">
                              <div>
                                <div className="flex items-start justify-between gap-2 mb-2">
                                  <h4 className="text-lg font-bold text-slate-800">{prog.name}</h4>
                                  <span className={`px-2.5 py-1 rounded-full text-xs font-semibold ${prog.freeSpots === 0 ? 'bg-red-100 text-red-800' : 'bg-emerald-100 text-emerald-800'}`}>
                                    {prog.freeSpots === 0 ? 'Plně obsazeno' : `${prog.freeSpots} volných míst`}
                                  </span>
                                </div>
                                <p className="text-xs text-slate-600 mb-3">{prog.description || 'Bez popisu'}</p>
                                <div className="text-xs text-slate-500 space-y-1 mb-4">
                                  <div>📍 Místo: <span className="font-medium text-slate-700">{prog.location || 'Neuvedeno'}</span></div>
                                  <div>⏰ Kdy: <span className="font-medium text-slate-700">{new Date(prog.startsAt).toLocaleString('cs-CZ')} – {new Date(prog.endsAt).toLocaleTimeString('cs-CZ')}</span></div>
                                  <div>👥 Kapacita: <span className="font-medium text-slate-700">{prog.signedUpCount} / {prog.capacity} přihlášeno ({Math.round(prog.fillRate * 100)}%)</span></div>
                                </div>
                              </div>

                              {token && (
                                <div className="pt-3 border-t border-slate-100 flex items-center justify-between gap-2">
                                  {isSignedUp ? (
                                    <button
                                      onClick={() => handleSignoutProgram(selectedEventId!, prog.id)}
                                      className="bg-red-50 hover:bg-red-100 text-red-700 px-3 py-1.5 rounded-lg text-xs font-semibold transition border border-red-200"
                                    >
                                      Odhlásit se
                                    </button>
                                  ) : (
                                    <button
                                      onClick={() => handleSignupProgram(selectedEventId!, prog.id)}
                                      disabled={prog.freeSpots === 0}
                                      className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition shadow-sm ${prog.freeSpots === 0 ? 'bg-slate-200 text-slate-400 cursor-not-allowed' : 'bg-emerald-700 hover:bg-emerald-800 text-white'}`}
                                    >
                                      {prog.freeSpots === 0 ? 'Obsazeno' : 'Přihlásit se'}
                                    </button>
                                  )}

                                  <div className="flex gap-1.5">
                                    {(user?.isAdmin || (eventDetail && eventDetail.organizerUserIds?.includes(user?.id || '')) || myRegistration?.roles?.includes('program_team')) && (
                                      <button
                                        onClick={() => openEditProgramModal(prog)}
                                        className="bg-slate-800 hover:bg-slate-900 text-white px-3 py-1.5 rounded-lg text-xs font-semibold transition"
                                      >
                                        Upravit
                                      </button>
                                    )}
                                    {(user?.isAdmin || (eventDetail && eventDetail.organizerUserIds?.includes(user?.id || ''))) && (
                                      <button
                                        onClick={() => handleDeleteProgram(selectedEventId!, prog.id)}
                                        className="bg-red-50 hover:bg-red-100 text-red-700 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition border border-red-200"
                                      >
                                        Smazat
                                      </button>
                                    )}
                                  </div>
                                </div>
                              )}
                            </div>
                          );
                        })
                      )}
                    </div>
                  </div>
                )}

                {/* My Schedule Tab View (US-F7.5) */}
                {activeTab === 'schedule' && (
                  <div className="space-y-6 mb-6">
                    <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
                      <h5 className="font-bold text-slate-800 text-sm mb-1">Můj osobní harmonogram (US-F7.5)</h5>
                      <p className="text-xs text-slate-600">Přehled programů, na které jste přihlášen/a, seřazený chronologicky podle času.</p>
                    </div>

                    <div className="space-y-3">
                      {mySchedule.length === 0 ? (
                        <div className="text-center py-8 text-slate-500 bg-slate-50 rounded-xl border border-slate-200 text-sm">
                          Nemáte v harmonogramu žádné přihlášené programy.
                        </div>
                      ) : (
                        mySchedule.map((item) => (
                          <div key={item.programId} className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm flex items-center justify-between">
                            <div>
                              <h5 className="font-bold text-slate-800 text-base">{item.name}</h5>
                              <div className="text-xs text-slate-600 space-x-3 mt-1">
                                <span>📍 {item.location || 'Neuvedeno'}</span>
                                <span>⏰ {new Date(item.startsAt).toLocaleString('cs-CZ')} – {new Date(item.endsAt).toLocaleTimeString('cs-CZ')}</span>
                              </div>
                            </div>
                            <div className="flex items-center gap-2">
                              <button
                                onClick={() => { const full = programs.find(p => p.id === item.programId) || item; setSelectedScheduleDetail(full); }}
                                className="bg-sky-50 hover:bg-sky-100 text-sky-800 px-3 py-1.5 rounded-lg text-xs font-semibold transition border border-sky-200"
                              >
                                Detail programu
                              </button>
                              <button
                                onClick={() => handleSignoutProgram(selectedEventId!, item.programId)}
                                className="bg-red-50 hover:bg-red-100 text-red-700 px-3 py-1.5 rounded-lg text-xs font-semibold transition border border-red-200"
                              >
                                Odhlásit se
                              </button>
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                )}

                {/* Occupancy & Team View Tab (US-F7.6) */}
                {activeTab === 'occupancy' && (
                  <div className="space-y-6 mb-6">
                    <div className="flex flex-wrap items-center justify-between gap-4 bg-slate-50 border border-slate-200 rounded-xl p-4">
                      <div>
                        <h5 className="font-bold text-slate-800 text-sm mb-1">Přehled obsazenosti programů (US-F7.6)</h5>
                        <p className="text-xs text-slate-600">Člen týmu programu vidí počty a zaplněnost. Pořadatelé a administrátoři mají navíc přístup ke jmenným seznamům přihlášených.</p>
                      </div>
                      <div className="flex items-center gap-3">
                        <label className="text-sm font-semibold text-slate-700">Řazení obsazenosti:</label>
                        <select
                          value={occupancySort}
                          onChange={(e) => setOccupancySort(e.target.value)}
                          className="border border-slate-300 rounded px-3 py-1.5 text-sm bg-white"
                        >
                          <option value="startsAt">Začátek (od nejbližšího)</option>
                          <option value="-startsAt">Začátek (od nejpozdějšího)</option>
                          <option value="fillRate">Zaplněnost (od nejméně zaplněných)</option>
                          <option value="-fillRate">Zaplněnost (od nejvíce zaplněných)</option>
                        </select>
                      </div>
                    </div>

                    <div className="overflow-x-auto bg-white border border-slate-200 rounded-xl shadow-sm">
                      <table className="w-full text-left text-sm">
                        <thead className="bg-slate-100 text-slate-600 uppercase text-xs">
                          <tr>
                            <th className="px-4 py-3">Název programu</th>
                            <th className="px-4 py-3">Čas</th>
                            <th className="px-4 py-3">Místo</th>
                            <th className="px-4 py-3">Kapacita</th>
                            <th className="px-4 py-3">Přihlášeno</th>
                            <th className="px-4 py-3">Volná místa</th>
                            <th className="px-4 py-3">Zaplněnost</th>
                            <th className="px-4 py-3 text-right">Akce</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {programOccupancy.length === 0 ? (
                            <tr>
                              <td colSpan={8} className="text-center py-6 text-slate-500">Žádná data obsazenosti.</td>
                            </tr>
                          ) : (
                            programOccupancy.map((occ) => {
                              const progItem = programs.find((p) => p.id === occ.programId);
                              return (
                                <tr key={occ.programId} className="hover:bg-slate-50">
                                  <td className="px-4 py-3 font-medium text-slate-800">{occ.name}</td>
                                  <td className="px-4 py-3 text-xs text-slate-600">
                                    {progItem ? `${new Date(progItem.startsAt).toLocaleDateString('cs-CZ')} ${new Date(progItem.startsAt).toLocaleTimeString('cs-CZ')}` : '-'}
                                  </td>
                                  <td className="px-4 py-3 text-xs text-slate-600">{progItem?.location || '-'}</td>
                                  <td className="px-4 py-3 text-xs text-slate-600">{occ.capacity}</td>
                                  <td className="px-4 py-3 font-semibold text-emerald-800">{occ.signedUpCount}</td>
                                  <td className="px-4 py-3 text-xs text-slate-600">{occ.freeSpots}</td>
                                  <td className="px-4 py-3">
                                    <div className="flex items-center gap-2">
                                      <div className="w-24 bg-slate-200 rounded-full h-2 overflow-hidden">
                                        <div className="bg-emerald-600 h-2 rounded-full" style={{ width: `${Math.min(100, occ.fillRate * 100)}%` }}></div>
                                      </div>
                                      <span className="text-xs font-semibold text-slate-700">{Math.round(occ.fillRate * 100)}%</span>
                                    </div>
                                  </td>
                                  <td className="px-4 py-3 text-right space-x-2">
                                    {token && (user?.isAdmin || (eventDetail && eventDetail.organizerUserIds?.includes(user?.id || ''))) && (
                                      <button
                                        onClick={() => fetchProgramSignups(selectedEventId!, occ.programId, progItem || occ)}
                                        className="bg-slate-800 hover:bg-slate-900 text-white px-3 py-1 rounded text-xs font-medium transition"
                                      >
                                        Jmenný seznam (Pořadatel)
                                      </button>
                                    )}
                                    {(user?.isAdmin || (eventDetail && eventDetail.organizerUserIds?.includes(user?.id || ''))) && (
                                      <button
                                        onClick={() => handleDeleteProgram(selectedEventId!, occ.programId)}
                                        className="bg-red-50 hover:bg-red-100 text-red-700 px-2 py-1 rounded text-xs font-semibold transition border border-red-200"
                                      >
                                        Smazat
                                      </button>
                                    )}
                                  </td>
                                </tr>
                              );
                            })
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}


                {activeTab === 'admin' && (user?.isAdmin || (eventDetail && eventDetail.organizerUserIds?.includes(user?.id || '')) || myRegistration?.roles?.includes('medic')) && (
                  <div className="space-y-6 mb-6">
                    <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 space-y-4">
                      <h5 className="font-bold text-slate-800 text-sm">Filtry a vyhledávání účastníků (US-F8.2)</h5>
                      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-5 gap-3">
                        <input
                          type="text"
                          placeholder="Hledat (jméno, e-mail, kód)..."
                          value={adminQuery}
                          onChange={(e) => setAdminQuery(e.target.value)}
                          className="border border-slate-300 rounded px-3 py-1.5 text-sm"
                        />
                        <select
                          value={filterRole}
                          onChange={(e) => setFilterRole(e.target.value)}
                          className="border border-slate-300 rounded px-3 py-1.5 text-sm bg-white"
                        >
                          <option value="">Všechny role</option>
                          <option value="participant">Účastník</option>
                          <option value="group_leader">Vedoucí skupiny</option>
                          <option value="medic">Zdravotník</option>
                          <option value="program_team">Tým programu</option>
                          <option value="organizer">Pořadatel</option>
                        </select>
                        <select
                          value={filterStatus}
                          onChange={(e) => setFilterStatus(e.target.value)}
                          className="border border-slate-300 rounded px-3 py-1.5 text-sm bg-white"
                        >
                          <option value="">Všechny stavy</option>
                          <option value="completed">Dokončeno</option>
                          <option value="awaiting_group">Čeká na skupinu</option>
                        </select>
                        <select
                          value={filterGroupId}
                          onChange={(e) => setFilterGroupId(e.target.value)}
                          className="border border-slate-300 rounded px-3 py-1.5 text-sm bg-white"
                        >
                          <option value="">Všechny skupiny</option>
                          <option value="none">Bez skupiny</option>
                          {groups.map((g: any) => (
                            <option key={g.id} value={g.id}>{g.name}</option>
                          ))}
                        </select>
                        <label className="flex items-center gap-2 text-sm text-slate-700 cursor-pointer">
                          <input
                            type="checkbox"
                            checked={filterMinorWithoutGroup}
                            onChange={(e) => setFilterMinorWithoutGroup(e.target.checked)}
                            className="rounded text-emerald-600 focus:ring-emerald-500"
                          />
                          <span>Nezletilí bez skupiny</span>
                        </label>
                      </div>
                    </div>

                    <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
                      <div className="px-6 py-4 bg-slate-50 border-b border-slate-200 flex justify-between items-center">
                        <h5 className="font-bold text-slate-800 text-sm">Seznam registrovaných (Celkem: {adminTotal})</h5>
                      </div>
                      <div className="overflow-x-auto">
                        <table className="w-full text-left text-xs">
                          <thead className="bg-slate-100 text-slate-600 uppercase font-semibold">
                            <tr>
                              <th className="px-4 py-2">Kód</th>
                              <th className="px-4 py-2">Jméno a příjmení</th>
                              <th className="px-4 py-2">Věk</th>
                              <th className="px-4 py-2">Role</th>
                              <th className="px-4 py-2">Skupina</th>
                              <th className="px-4 py-2">Stav</th>
                              <th className="px-4 py-2 text-right">Akce</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-slate-100">
                            {adminRegistrations.map((reg: any) => (
                              <tr key={reg.id} className="hover:bg-slate-50">
                                <td className="px-4 py-2.5 font-mono font-bold text-emerald-800">{reg.code}</td>
                                <td className="px-4 py-2.5 font-medium text-slate-800">
                                  {reg.data?.basic?.firstName} {reg.data?.basic?.lastName}
                                  {reg.isMinor && <span className="ml-2 bg-amber-100 text-amber-800 px-1.5 py-0.5 rounded text-[10px]">Nezletilý</span>}
                                </td>
                                <td className="px-4 py-2.5 text-slate-600">{reg.ageAtEventStart} let</td>
                                <td className="px-4 py-2.5 text-slate-600">{reg.roles.join(', ')}</td>
                                <td className="px-4 py-2.5 text-slate-600">{reg.groupName || '–'}</td>
                                <td className="px-4 py-2.5">
                                  <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${reg.status === 'completed' ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'}`}>
                                    {reg.status}
                                  </span>
                                </td>
                                <td className="px-4 py-2.5 text-right space-x-2">
                                  <button
                                    onClick={() => handleFetchParticipantDetail(selectedEventId!, reg.id)}
                                    className="text-sky-700 hover:underline font-medium"
                                  >
                                    Detail
                                  </button>
                                  {(user?.isAdmin || (eventDetail && eventDetail.organizerUserIds?.includes(user?.id || ''))) && (
                                    <button
                                      onClick={() => {
                                        setEditingRolesRegId(reg.id);
                                        setEditingRolesList(reg.roles || ['participant']);
                                      }}
                                      className="text-purple-700 hover:underline font-medium"
                                    >
                                      Role
                                    </button>
                                  )}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                      <div className="flex items-center justify-between p-4 border-t border-slate-200 text-sm">
                        <button type="button" disabled={adminPage <= 1} onClick={() => setAdminPage((page) => page - 1)} className="px-3 py-1 border rounded disabled:opacity-50">
                          Předchozí
                        </button>
                        <span>Strana {adminPage} z {Math.max(1, Math.ceil(adminTotal / 20))}</span>
                        <button type="button" disabled={adminPage * 20 >= adminTotal} onClick={() => setAdminPage((page) => page + 1)} className="px-3 py-1 border rounded disabled:opacity-50">
                          Další
                        </button>
                      </div>
                    </div>

                    {selectedParticipantDetail && (
                      <section aria-label="Detail účastníka" className="bg-white border border-slate-200 rounded-xl p-4">
                        <div className="flex justify-between items-center mb-3">
                          <h5 className="font-bold">Detail účastníka: {selectedParticipantDetail.code}</h5>
                          <button type="button" onClick={() => setSelectedParticipantDetail(null)}>Zavřít detail</button>
                        </div>
                        <div className="mb-3 flex flex-wrap gap-4 text-xs text-slate-700 bg-slate-50 p-2 rounded border border-slate-200">
                          <div><span className="font-semibold">Role:</span> {selectedParticipantDetail.roles?.join(', ')}</div>
                          <div><span className="font-semibold">Skupina:</span> {selectedParticipantDetail.groupName || '–'}</div>
                        </div>
                        <dl className="space-y-3 text-sm">
                          {Object.entries(selectedParticipantDetail.data || {}).map(([category, fields]) => (
                            <div key={category}>
                              <dt className="font-semibold">{({ basic: 'Základní údaje', contact: 'Kontaktní údaje', health: 'Zdravotní údaje', diet: 'Stravovací omezení' } as Record<string, string>)[category] || category}</dt>
                              <dd className="space-y-1 break-words">
                                {Object.entries((fields || {}) as Record<string, unknown>).map(([field, value]) => (
                                  <div key={field}>
                                    <span className="font-medium">{({ firstName: 'Jméno', lastName: 'Příjmení', birthDate: 'Datum narození', email: 'E-mail', phone: 'Telefon', conditions: 'Zdravotní omezení', allergies: 'Alergie', medications: 'Léky', restrictions: 'Stravovací omezení', note: 'Poznámka' } as Record<string, string>)[field] || field}: </span>
                                    {value == null || value === '' ? 'Neuvedeno' : Array.isArray(value) ? value.join(', ') : String(value)}
                                  </div>
                                ))}
                              </dd>
                            </div>
                          ))}
                        </dl>
                      </section>
                    )}

                    {editingRolesRegId && (user?.isAdmin || eventDetail.organizerUserIds?.includes(user?.id || '')) && (
                      <form onSubmit={(event) => { event.preventDefault(); handleSaveRoles(selectedEventId, editingRolesRegId); }} className="bg-white border border-slate-200 rounded-xl p-4 space-y-3" aria-label="Úprava rolí účastníka">
                        <h5 className="font-bold">Upravit role účastníka</h5>
                        <div className="flex flex-wrap gap-4">
                          {([['participant', 'Účastník'], ['group_leader', 'Vedoucí skupiny'], ['medic', 'Zdravotník'], ['program_team', 'Tým programu'], ['organizer', 'Pořadatel']] as const).map(([role, label]) => (
                            <label key={role} className="flex items-center gap-2 text-sm">
                              <input type="checkbox" checked={editingRolesList.includes(role)} onChange={(event) => setEditingRolesList((roles) => event.target.checked ? [...roles, role] : roles.filter((value) => value !== role))} />
                              {label}
                            </label>
                          ))}
                        </div>
                        <div className="flex gap-3">
                          <button type="submit" disabled={editingRolesList.length === 0} className="px-3 py-2 bg-emerald-700 text-white rounded disabled:opacity-50">Uložit role</button>
                          <button type="button" onClick={() => setEditingRolesRegId(null)}>Zrušit úpravu rolí</button>
                        </div>
                      </form>
                    )}
                  </div>
                )}

                {activeTab === 'exports' && (user?.isAdmin || eventDetail?.organizerUserIds?.includes(user?.id || '') || myRegistration?.roles?.includes('medic')) && (
                  <div className="space-y-6 mb-6 bg-white border border-slate-200 rounded-xl p-6 shadow-sm">
                    <h3 className="text-xl font-bold text-slate-800">Export dat do CSV s výběrem sloupců (US-F8.4)</h3>
                    <p className="text-sm text-slate-600">Vyberte sloupce, které chcete exportovat. Ve výchozím stavu není vybrán žádný sloupec. Export respektuje aktuálně nastavené filtry a vaše oprávnění.</p>
                    
                    <div className="space-y-4">
                      <div className="flex gap-3">
                        <button
                          type="button"
                          onClick={() => setSelectedExportColumns(exportColumns.map(c => c.key))}
                          className="px-3 py-1 bg-slate-200 hover:bg-slate-300 text-slate-800 rounded text-xs font-medium"
                        >
                          Vybrat vše
                        </button>
                        <button
                          type="button"
                          onClick={() => setSelectedExportColumns([])}
                          className="px-3 py-1 bg-slate-200 hover:bg-slate-300 text-slate-800 rounded text-xs font-medium"
                        >
                          Zrušit výběr
                        </button>
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3 bg-slate-50 p-4 rounded-xl border border-slate-200">
                        {exportColumns.map((col: any) => (
                          <label key={col.key} className="flex items-center gap-2 text-sm text-slate-700 cursor-pointer">
                            <input
                              type="checkbox"
                              checked={selectedExportColumns.includes(col.key)}
                              onChange={(e) => {
                                const checked = e.target.checked;
                                setSelectedExportColumns(prev => checked ? [...prev, col.key] : prev.filter(k => k !== col.key));
                              }}
                              className="rounded text-emerald-600 focus:ring-emerald-500"
                            />
                            <span>{col.label} <span className="text-xs text-slate-500 font-mono">({col.category})</span></span>
                          </label>
                        ))}
                      </div>

                      <div className="flex items-center justify-between pt-2">
                        <div className="text-xs text-slate-500">
                          Vybráno sloupců: <span className="font-bold text-slate-800">{selectedExportColumns.length}</span>
                        </div>
                        <button
                          type="button"
                          onClick={() => handleRunExport(selectedEventId)}
                          disabled={selectedExportColumns.length === 0}
                          className="bg-emerald-700 hover:bg-emerald-800 text-white px-6 py-2.5 rounded-lg text-sm font-medium transition shadow-sm disabled:opacity-50"
                        >
                          Stáhnout CSV export (UTF-8 s BOM)
                        </button>
                      </div>
                    </div>
                  </div>
                )}

                {activeTab === 'audit' && (user?.isAdmin || eventDetail?.organizerUserIds?.includes(user?.id || '')) && (
                  <div className="space-y-6 mb-6 bg-white border border-slate-200 rounded-xl p-6 shadow-sm">
                    <h3 className="text-xl font-bold text-slate-800">Historie operací / Audit Log (US-F9.2) – Celkem záznamů: {auditTotal}</h3>
                    <p className="text-sm text-slate-600">Přehled zaznamenaných změn a operací na akci, seřazený od nejnovějšího.</p>

                    <div className="flex flex-wrap gap-3 bg-slate-50 p-4 rounded-xl border border-slate-200">
                      <select
                        value={auditActionFilter}
                        onChange={(e) => setAuditActionFilter(e.target.value)}
                        className="border border-slate-300 rounded px-3 py-1.5 text-sm bg-white"
                      >
                        <option value="">Všechny typy operací</option>
                        <option value="registration.created">registration.created</option>
                        <option value="registration.updated">registration.updated</option>
                        <option value="registration.roles_changed">registration.roles_changed</option>
                        <option value="group.created">group.created</option>
                        <option value="group.member_joined">group.member_joined</option>
                        <option value="group.member_removed">group.member_removed</option>
                        <option value="program.signed_up">program.signed_up</option>
                        <option value="program.signed_out">program.signed_out</option>
                        <option value="export.created">export.created</option>
                      </select>
                      <input
                        type="text"
                        placeholder="Filtrovat dle aktéra (User UUID)..."
                        value={auditActorFilter}
                        onChange={(e) => setAuditActorFilter(e.target.value)}
                        className="border border-slate-300 rounded px-3 py-1.5 text-sm"
                      />
                      <input
                        type="text"
                        placeholder="Filtrovat dle dotčeného ID..."
                        value={auditTargetFilter}
                        onChange={(e) => setAuditTargetFilter(e.target.value)}
                        className="border border-slate-300 rounded px-3 py-1.5 text-sm"
                      />
                    </div>

                    <div className="border border-slate-200 rounded-xl overflow-hidden shadow-sm">
                      <div className="overflow-x-auto">
                        <table className="w-full text-left text-xs">
                          <thead className="bg-slate-100 text-slate-600 uppercase font-semibold">
                            <tr>
                              <th className="px-4 py-2">Čas</th>
                              <th className="px-4 py-2">Akce</th>
                              <th className="px-4 py-2">Typ cíle</th>
                              <th className="px-4 py-2">Aktér (UUID)</th>
                              <th className="px-4 py-2">Podrobnosti</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-slate-200">
                            {auditLogs.length === 0 ? (
                              <tr>
                                <td colSpan={5} className="px-4 py-6 text-center text-slate-500">Žádné záznamy v historii</td>
                              </tr>
                            ) : (
                              auditLogs.map((log: any) => (
                                <tr key={log.id} className="hover:bg-slate-50">
                                  <td className="px-4 py-2 font-mono text-slate-600">{log.at ? new Date(log.at).toLocaleString('cs-CZ') : '–'}</td>
                                  <td className="px-4 py-2 font-semibold text-emerald-800">{log.action}</td>
                                  <td className="px-4 py-2">{log.targetType || '–'}</td>
                                  <td className="px-4 py-2 font-mono text-xs text-slate-500">{log.actorUserId || '–'}</td>
                                  <td className="px-4 py-2 font-mono text-xs text-slate-700">{JSON.stringify(log.details || {})}</td>
                                </tr>
                              ))
                            )}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  </div>
                )}


                {activeTab === 'my' && (
                  /* SLICE-2 Registration section */
                  <div className="border-t border-slate-200 pt-6">
                  <h4 className="text-xl font-bold text-slate-800 mb-4">Registrace na akci & Správa údajů (SLICE-2)</h4>
                  {myRegistration ? (
                    <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-6 space-y-4">
                      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
                        <div>
                          <div className="text-xs uppercase tracking-wide text-emerald-800 font-semibold mb-1">Stav registrace</div>
                          <div className="text-lg font-bold text-emerald-900 flex items-center gap-3">
                            <span>{myRegistration.status === 'completed' ? '🟢 Dokončena' : '🟡 Čeká na skupinu (awaiting_group)'}</span>
                            <span className="bg-white px-3 py-1 rounded-lg border border-emerald-300 text-emerald-800 font-mono text-base font-bold shadow-sm">
                              Kód: {myRegistration.code}
                            </span>
                          </div>
                          {myRegistration.blockingReasons?.length > 0 && (
                            <div className="text-xs text-amber-700 mt-1">Důvod blokování: {myRegistration.blockingReasons.join(', ')}</div>
                          )}
                        </div>
                        {isRegistrationOpen ? (
                          <button
                            onClick={() => setIsEditingReg(!isEditingReg)}
                            className="bg-emerald-700 hover:bg-emerald-800 text-white px-4 py-2 rounded-lg text-sm font-medium transition shadow-sm"
                          >
                            {isEditingReg ? 'Zavřít úpravy' : 'Upravit mé údaje (US-F2.4)'}
                          </button>
                        ) : (
                          <span className="text-xs bg-amber-100 text-amber-800 px-3 py-1.5 rounded-lg font-medium">
                            🔒 Registrace je uzavřena – údaje jsou pouze pro čtení (US-F2.4 AK2)
                          </span>
                        )}
                      </div>

                      {!isEditingReg ? (
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm text-slate-700 bg-white p-4 rounded-lg border border-emerald-100">
                          <div>
                            <span className="font-semibold">Jméno a příjmení:</span> {myRegistration.data.basic?.firstName} {myRegistration.data.basic?.lastName}
                          </div>
                          <div>
                            <span className="font-semibold">Datum narození:</span> {myRegistration.data.basic?.birthDate} (Věk: {myRegistration.ageAtEventStart} let, {myRegistration.isMinor ? 'Nezletilý' : 'Plnoletý'})
                          </div>
                          <div>
                            <span className="font-semibold">E-mail:</span> {myRegistration.data.contact?.email}
                          </div>
                          <div>
                            <span className="font-semibold">Telefon:</span> {myRegistration.data.contact?.phone}
                          </div>
                          <div>
                            <span className="font-semibold">Zdravotní údaje / Alergie:</span> {myRegistration.data.health?.allergies || 'Žádné'}
                          </div>
                          <div>
                            <span className="font-semibold">Stravování:</span> {myRegistration.data.diet?.restrictions?.join(', ') || 'Bez omezení'} ({myRegistration.data.diet?.note || 'Bez poznámky'})
                          </div>
                        </div>
                      ) : (
                        <form onSubmit={handlePatchRegistration} className="bg-white p-6 rounded-lg border border-emerald-200 space-y-4">
                          <h5 className="font-bold text-slate-800">Úprava údajů registrace</h5>
                          <div className="grid grid-cols-2 gap-4">
                            <div>
                              <label className="block text-xs font-medium text-slate-700 mb-1">Jméno</label>
                              <input
                                type="text"
                                required
                                value={regForm.firstName}
                                onChange={(e) => setRegForm({ ...regForm, firstName: e.target.value })}
                                className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                              />
                            </div>
                            <div>
                              <label className="block text-xs font-medium text-slate-700 mb-1">Příjmení</label>
                              <input
                                type="text"
                                required
                                value={regForm.lastName}
                                onChange={(e) => setRegForm({ ...regForm, lastName: e.target.value })}
                                className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                              />
                            </div>
                          </div>
                          <div className="grid grid-cols-3 gap-4">
                            <div>
                              <label className="block text-xs font-medium text-slate-700 mb-1">Datum narození</label>
                              <input
                                type="date"
                                required
                                value={regForm.birthDate}
                                onChange={(e) => setRegForm({ ...regForm, birthDate: e.target.value })}
                                className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                              />
                            </div>
                            <div>
                              <label className="block text-xs font-medium text-slate-700 mb-1">E-mail</label>
                              <input
                                type="email"
                                required
                                value={regForm.email}
                                onChange={(e) => setRegForm({ ...regForm, email: e.target.value })}
                                className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                              />
                            </div>
                            <div>
                              <label className="block text-xs font-medium text-slate-700 mb-1">Telefon</label>
                              <input
                                type="text"
                                required
                                value={regForm.phone}
                                onChange={(e) => setRegForm({ ...regForm, phone: e.target.value })}
                                className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                              />
                            </div>
                          </div>
                          <div className="grid grid-cols-3 gap-4">
                            <div>
                              <label className="block text-xs font-medium text-slate-700 mb-1">Zdravotní omezení</label>
                              <input
                                type="text"
                                value={regForm.conditions}
                                onChange={(e) => setRegForm({ ...regForm, conditions: e.target.value })}
                                className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                              />
                            </div>
                            <div>
                              <label className="block text-xs font-medium text-slate-700 mb-1">Alergie</label>
                              <input
                                type="text"
                                value={regForm.allergies}
                                onChange={(e) => setRegForm({ ...regForm, allergies: e.target.value })}
                                className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                              />
                            </div>
                            <div>
                              <label className="block text-xs font-medium text-slate-700 mb-1">Léky</label>
                              <input
                                type="text"
                                value={regForm.medications}
                                onChange={(e) => setRegForm({ ...regForm, medications: e.target.value })}
                                className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                              />
                            </div>
                          </div>
                          <div className="border-t border-slate-200 pt-3">
                            <div className="text-xs font-bold text-emerald-800 uppercase tracking-wide mb-2">4. Stravovací omezení</div>
                            <div className="flex items-center gap-4 text-sm mb-2">
                              {['vegetarian', 'vegan', 'gluten_free', 'lactose_free', 'other'].map((opt) => (
                                <label key={opt} className="flex items-center gap-1.5 cursor-pointer text-xs">
                                  <input
                                    type="checkbox"
                                    checked={regForm.dietRestrictions.includes(opt)}
                                    onChange={(e) => {
                                      const checked = e.target.checked;
                                      if (checked) {
                                        setRegForm({ ...regForm, dietRestrictions: [...regForm.dietRestrictions, opt] });
                                      } else {
                                        setRegForm({ ...regForm, dietRestrictions: regForm.dietRestrictions.filter((r) => r !== opt) });
                                      }
                                    }}
                                    className="rounded text-emerald-600"
                                  />
                                  <span className="capitalize">{opt.replace('_', ' ')}</span>
                                </label>
                              ))}
                            </div>
                            <div>
                              <label className="block text-xs font-medium text-slate-700 mb-1">Poznámka ke stravování</label>
                              <input
                                type="text"
                                value={regForm.dietNote}
                                onChange={(e) => setRegForm({ ...regForm, dietNote: e.target.value })}
                                className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                              />
                            </div>
                          </div>

                          <div className="flex justify-end gap-2">
                            <button
                              type="button"
                              onClick={() => setIsEditingReg(false)}
                              className="px-3 py-1.5 text-xs text-slate-600 hover:bg-slate-100 rounded"
                            >
                              Zrušit
                            </button>
                            <button
                              type="submit"
                              className="px-4 py-1.5 text-xs bg-emerald-700 hover:bg-emerald-800 text-white rounded font-medium"
                            >
                              Uložit změny
                            </button>
                          </div>
                        </form>
                      )}

                      {/* SLICE-3 Group & Leader Management section */}
                      <div className="border-t border-emerald-200 pt-6 mt-6">
                        <h5 className="text-lg font-bold text-emerald-900 mb-3">Skupina & Vedoucí (SLICE-3)</h5>
                        <div className="space-y-4">
                          {myRegistration.roles?.includes('group_leader') && (!selectedGroupDetail || selectedGroupDetail.leaderRegistrationId !== myRegistration.id) && (
                            <div className="bg-white border border-emerald-300 rounded-lg p-4 shadow-sm">
                              <h6 className="font-bold text-slate-800 text-sm mb-1">Založení nové skupiny (US-F4.1)</h6>
                              <p className="text-xs text-slate-600 mb-3">Jako vedoucí skupiny můžete založit skupinu a získat kód pro připojení členů.</p>
                              <form onSubmit={handleCreateGroup} className="flex gap-2">
                                <input
                                  type="text"
                                  placeholder="Název skupiny (např. Vlčata)"
                                  required
                                  value={newGroupName}
                                  onChange={(e) => setNewGroupName(e.target.value)}
                                  className="flex-1 border border-slate-300 rounded px-3 py-1.5 text-sm"
                                />
                                <button
                                  type="submit"
                                  className="bg-emerald-700 hover:bg-emerald-800 text-white px-3 py-1.5 rounded text-sm font-medium"
                                >
                                  Založit skupinu
                                </button>
                              </form>
                            </div>
                          )}

                          {!myRegistration.groupId && (!myRegistration.roles?.includes('group_leader') || selectedGroupDetail?.leaderRegistrationId !== myRegistration.id) && (
                            <div className="bg-white border border-emerald-300 rounded-lg p-4 shadow-sm">
                              <h6 className="font-bold text-slate-800 text-sm mb-1">Připojení do skupiny kódem (US-F4.2)</h6>
                              <p className="text-xs text-slate-600 mb-3">Zadejte kód skupiny pro připojení ke svému vedoucímu.</p>
                              <form onSubmit={handleJoinGroupByCode} className="flex gap-2">
                                <input
                                  type="text"
                                  placeholder="Kód skupiny (např. AB12CD)"
                                  required
                                  value={joinCodeInput}
                                  onChange={(e) => setJoinCodeInput(e.target.value)}
                                  className="flex-1 border border-slate-300 rounded px-3 py-1.5 text-sm uppercase font-mono tracking-wider"
                                />
                                <button
                                  type="submit"
                                  className="bg-sky-700 hover:bg-sky-800 text-white px-3 py-1.5 rounded text-sm font-medium"
                                >
                                  Připojit se
                                </button>
                              </form>
                            </div>
                          )}

                          {selectedGroupDetail && (
                            <div className="bg-white border border-emerald-300 rounded-lg p-4 shadow-sm space-y-3">
                              <div className="flex items-center justify-between">
                                <div>
                                  <div className="text-xs text-slate-500 font-semibold uppercase">Skupina</div>
                                  <div className="text-base font-bold text-slate-800">{selectedGroupDetail.name}</div>
                                  <div className="text-xs text-slate-600">Vedoucí: <span className="font-semibold">{selectedGroupDetail.leaderName}</span></div>
                                </div>
                                <div className="flex items-center gap-2">
                                  <span className="bg-slate-100 px-2.5 py-1 rounded border border-slate-200 font-mono text-xs font-bold text-slate-800">
                                    Kód: {selectedGroupDetail.joinCode}
                                  </span>
                                  <span className="bg-emerald-100 text-emerald-800 px-2.5 py-1 rounded text-xs font-bold">
                                    Členů: {selectedGroupDetail.memberCount}
                                  </span>
                                </div>
                              </div>

                              <div>
                                <div className="text-xs font-bold text-slate-700 uppercase mb-2">Seznam členů (US-F4.3)</div>
                                <div className="overflow-x-auto">
                                  <table className="w-full text-left text-xs">
                                    <thead className="bg-slate-100 text-slate-600 uppercase">
                                      <tr>
                                        <th className="px-2 py-1.5">Kód</th>
                                        <th className="px-2 py-1.5">Jméno</th>
                                        <th className="px-2 py-1.5">Věk</th>
                                        <th className="px-2 py-1.5">Role/Stav</th>
                                        {(user?.isAdmin || selectedGroupDetail.leaderRegistrationId === myRegistration.id || (eventDetail && eventDetail.organizerUserIds?.includes(user?.id || ''))) && (
                                          <th className="px-2 py-1.5 text-right">Akce</th>
                                        )}
                                      </tr>
                                    </thead>
                                    <tbody className="divide-y divide-slate-100">
                                      {selectedGroupDetail.members?.map((m: any) => (
                                        <tr key={m.registrationId} className="hover:bg-slate-50">
                                          <td className="px-2 py-1.5 font-mono">{m.code}</td>
                                          <td className="px-2 py-1.5 font-medium text-slate-800">
                                            {m.firstName} {m.lastName}
                                            {m.isLeader && <span className="ml-1.5 bg-purple-100 text-purple-800 text-[9px] px-1.5 py-0.5 rounded font-semibold">Vedoucí</span>}
                                            {m.isMinor && <span className="ml-1.5 bg-amber-100 text-amber-800 text-[9px] px-1.5 py-0.5 rounded font-semibold">Nezletilý</span>}
                                          </td>
                                          <td className="px-2 py-1.5 text-slate-600">{m.ageAtEventStart} let</td>
                                          <td className="px-2 py-1.5 text-slate-600">
                                            {m.isLeader ? 'Vedoucí' : (m.isMinor ? 'Nezletilý člen' : 'Dospělý člen')}
                                          </td>
                                          {(user?.isAdmin || selectedGroupDetail.leaderRegistrationId === myRegistration.id || (eventDetail && eventDetail.organizerUserIds?.includes(user?.id || ''))) && (
                                            <td className="px-2 py-1.5 text-right">
                                              <button
                                                onClick={() => handleRemoveMember(selectedGroupDetail.id, m.registrationId)}
                                                className="text-red-600 hover:text-red-800 text-[11px] font-medium px-2 py-0.5 rounded bg-red-50 hover:bg-red-100 transition"
                                              >
                                                Odebrat
                                              </button>
                                            </td>
                                          )}
                                        </tr>
                                      ))}
                                    </tbody>
                                  </table>
                                </div>
                              </div>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  ) : (
                    <form onSubmit={handleRegister} className="bg-slate-50 border border-slate-200 rounded-xl p-6 space-y-4">
                      <h5 className="font-bold text-slate-800 text-base">Vyplnit registrační formulář (US-F2.1)</h5>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <label className="block text-xs font-medium text-slate-700 mb-1">Role</label>
                          <select
                            value={regForm.role}
                            onChange={(e) => setRegForm({ ...regForm, role: e.target.value })}
                            className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                          >
                            <option value="participant">Účastník (participant)</option>
                            <option value="group_leader">Vedoucí skupiny (group_leader)</option>
                          </select>
                        </div>
                        <div>
                          <label className="block text-xs font-medium text-slate-700 mb-1">Kód skupiny (volitelně)</label>
                          <input
                            type="text"
                            placeholder="Např. ABC123"
                            value={regForm.groupCode}
                            onChange={(e) => setRegForm({ ...regForm, groupCode: e.target.value })}
                            className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm uppercase"
                          />
                        </div>
                      </div>

                      <div className="border-t border-slate-200 pt-3">
                        <div className="text-xs font-bold text-emerald-800 uppercase tracking-wide mb-2">1. Základní údaje</div>
                        <div className="grid grid-cols-3 gap-4">
                          <div>
                            <label className="block text-xs font-medium text-slate-700 mb-1">Jméno</label>
                            <input
                              type="text"
                              required
                              value={regForm.firstName}
                              onChange={(e) => setRegForm({ ...regForm, firstName: e.target.value })}
                              className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                            />
                          </div>
                          <div>
                            <label className="block text-xs font-medium text-slate-700 mb-1">Příjmení</label>
                            <input
                              type="text"
                              required
                              value={regForm.lastName}
                              onChange={(e) => setRegForm({ ...regForm, lastName: e.target.value })}
                              className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                            />
                          </div>
                          <div>
                            <label className="block text-xs font-medium text-slate-700 mb-1">Datum narození</label>
                            <input
                              type="date"
                              required
                              value={regForm.birthDate}
                              onChange={(e) => setRegForm({ ...regForm, birthDate: e.target.value })}
                              className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                            />
                          </div>
                        </div>
                      </div>

                      <div className="border-t border-slate-200 pt-3">
                        <div className="text-xs font-bold text-emerald-800 uppercase tracking-wide mb-2">2. Kontaktní údaje</div>
                        <div className="grid grid-cols-2 gap-4">
                          <div>
                            <label className="block text-xs font-medium text-slate-700 mb-1">E-mail</label>
                            <input
                              type="email"
                              required
                              value={regForm.email}
                              onChange={(e) => setRegForm({ ...regForm, email: e.target.value })}
                              className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                            />
                          </div>
                          <div>
                            <label className="block text-xs font-medium text-slate-700 mb-1">Telefon (+420...)</label>
                            <input
                              type="text"
                              required
                              placeholder="+420 123 456 789"
                              value={regForm.phone}
                              onChange={(e) => setRegForm({ ...regForm, phone: e.target.value })}
                              className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                            />
                          </div>
                        </div>
                      </div>

                      <div className="border-t border-slate-200 pt-3">
                        <div className="text-xs font-bold text-emerald-800 uppercase tracking-wide mb-2">3. Zdravotní údaje</div>
                        <div className="grid grid-cols-3 gap-4">
                          <div>
                            <label className="block text-xs font-medium text-slate-700 mb-1">Omezení</label>
                            <input
                              type="text"
                              value={regForm.conditions}
                              onChange={(e) => setRegForm({ ...regForm, conditions: e.target.value })}
                              className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                            />
                          </div>
                          <div>
                            <label className="block text-xs font-medium text-slate-700 mb-1">Alergie</label>
                            <input
                              type="text"
                              value={regForm.allergies}
                              onChange={(e) => setRegForm({ ...regForm, allergies: e.target.value })}
                              className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                            />
                          </div>
                          <div>
                            <label className="block text-xs font-medium text-slate-700 mb-1">Léky</label>
                            <input
                              type="text"
                              value={regForm.medications}
                              onChange={(e) => setRegForm({ ...regForm, medications: e.target.value })}
                              className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                            />
                          </div>
                        </div>
                      </div>

                      <div className="border-t border-slate-200 pt-3">
                        <div className="text-xs font-bold text-emerald-800 uppercase tracking-wide mb-2">4. Stravovací omezení</div>
                        <div className="flex items-center gap-4 text-sm mb-2">
                          {['vegetarian', 'vegan', 'gluten_free', 'lactose_free', 'other'].map((opt) => (
                            <label key={opt} className="flex items-center gap-1.5 cursor-pointer">
                              <input
                                type="checkbox"
                                checked={regForm.dietRestrictions.includes(opt)}
                                onChange={(e) => {
                                  const checked = e.target.checked;
                                  if (checked) {
                                    setRegForm({ ...regForm, dietRestrictions: [...regForm.dietRestrictions, opt] });
                                  } else {
                                    setRegForm({ ...regForm, dietRestrictions: regForm.dietRestrictions.filter((r) => r !== opt) });
                                  }
                                }}
                                className="rounded text-emerald-600"
                              />
                              <span className="capitalize">{opt.replace('_', ' ')}</span>
                            </label>
                          ))}
                        </div>
                        <div>
                          <label className="block text-xs font-medium text-slate-700 mb-1">Poznámka ke stravování</label>
                          <input
                            type="text"
                            value={regForm.dietNote}
                            onChange={(e) => setRegForm({ ...regForm, dietNote: e.target.value })}
                            className="w-full border border-slate-300 rounded px-3 py-1.5 text-sm"
                          />
                        </div>
                      </div>

                      <div className="pt-3">
                        <button
                          type="submit"
                          className="w-full bg-emerald-700 hover:bg-emerald-800 text-white py-2.5 rounded-lg text-sm font-semibold transition shadow-sm"
                        >
                          Dokončit registraci na akci
                        </button>
                      </div>
                    </form>
                  )}
                </div>
                )}
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {events.map((ev) => (
                  <div
                    key={ev.id}
                    onClick={() => setSelectedEventId(ev.id)}
                    className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm hover:shadow-md hover:border-emerald-500 transition cursor-pointer flex flex-col justify-between"
                  >
                    <div>
                      <h3 className="text-lg font-bold text-slate-800 mb-2">{ev.name}</h3>
                      <p className="text-xs text-slate-500 mb-4">📅 {ev.startDate} – {ev.endDate}</p>
                      <div className="text-sm text-slate-600 space-y-1">
                        <div>Kapacita: {ev.capacity ? `${ev.registeredCount} / ${ev.capacity}` : 'Neomezeno'}</div>
                      </div>
                    </div>
                    <div className="mt-6 pt-4 border-t border-slate-100 flex items-center justify-between text-xs text-emerald-700 font-semibold">
                      <span>Detail akce →</span>
                    </div>
                  </div>
                ))}
              </div>
            )}


            {showCreateProgramModal && (
              <div className="fixed inset-0 bg-slate-900/50 flex items-center justify-center p-4 z-50">
                <div className="bg-white rounded-xl max-w-lg w-full p-6 shadow-xl max-h-[90vh] overflow-y-auto">
                  <h3 className="text-xl font-bold mb-4 text-slate-800">{editingProgramId ? 'Úprava programu (US-F7.3)' : 'Založení nového programu (US-F7.3)'}</h3>
                  <form onSubmit={handleSaveProgram} className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-slate-700 mb-1">Název programu</label>
                      <input
                        type="text"
                        required
                        value={programForm.name}
                        onChange={(e) => setProgramForm({ ...programForm, name: e.target.value })}
                        className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-slate-700 mb-1">Popis</label>
                      <textarea
                        value={programForm.description}
                        onChange={(e) => setProgramForm({ ...programForm, description: e.target.value })}
                        className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        rows={3}
                      />
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Začátek programu</label>
                        <input
                          type="datetime-local"
                          required
                          value={programForm.startsAt}
                          onChange={(e) => setProgramForm({ ...programForm, startsAt: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Konec programu</label>
                        <input
                          type="datetime-local"
                          required
                          value={programForm.endsAt}
                          onChange={(e) => setProgramForm({ ...programForm, endsAt: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Místo konání</label>
                        <input
                          type="text"
                          required
                          value={programForm.location}
                          onChange={(e) => setProgramForm({ ...programForm, location: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Kapacita (min. 1)</label>
                        <input
                          type="number"
                          min="1"
                          required
                          value={programForm.capacity}
                          onChange={(e) => setProgramForm({ ...programForm, capacity: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-slate-700 mb-1">Dostupné pro role (US-F7.1):</label>
                      <div className="flex gap-4">
                        {['participant', 'group_leader'].map((role) => (
                          <label key={role} className="flex items-center gap-2 text-sm text-slate-700 cursor-pointer">
                            <input
                              type="checkbox"
                              checked={programForm.availableForRoles.includes(role)}
                              onChange={(e) => {
                                const checked = e.target.checked;
                                if (checked) {
                                  setProgramForm({
                                    ...programForm,
                                    availableForRoles: [...programForm.availableForRoles, role],
                                  });
                                } else {
                                  setProgramForm({
                                    ...programForm,
                                    availableForRoles: programForm.availableForRoles.filter((r) => r !== role),
                                  });
                                }
                              }}
                              className="rounded text-emerald-600 focus:ring-emerald-500"
                            />
                            <span className="capitalize">{role.replace('_', ' ')}</span>
                          </label>
                        ))}
                      </div>
                    </div>

                    <div className="flex justify-end gap-3 pt-4 border-t border-slate-100">
                      <button
                        type="button"
                        onClick={() => setShowCreateProgramModal(false)}
                        className="px-4 py-2 text-sm text-slate-600 hover:bg-slate-100 rounded-lg transition"
                      >
                        Zrušit
                      </button>
                      <button
                        type="submit"
                        className="px-4 py-2 text-sm bg-emerald-700 hover:bg-emerald-800 text-white rounded-lg transition font-medium"
                      >
                        {editingProgramId ? 'Uložit změny' : 'Vytvořit program'}
                      </button>
                    </div>
                  </form>
                </div>
              </div>
            )}


            {selectedScheduleDetail && (
              <div className="fixed inset-0 bg-slate-900/50 flex items-center justify-center p-4 z-50">
                <div className="bg-white rounded-xl max-w-md w-full p-6 shadow-xl space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-xl font-bold text-slate-800">{selectedScheduleDetail.name}</h3>
                    <button
                      onClick={() => setSelectedScheduleDetail(null)}
                      className="text-slate-500 hover:text-slate-800 font-bold text-lg"
                    >
                      ✕
                    </button>
                  </div>
                  <p className="text-sm text-slate-600">{selectedScheduleDetail.description || 'Bez popisu'}</p>
                  <div className="text-xs text-slate-500 space-y-1 bg-slate-50 p-3 rounded-lg border border-slate-200">
                    <div>📍 Místo: <span className="font-semibold text-slate-700">{selectedScheduleDetail.location || 'Neuvedeno'}</span></div>
                    <div>⏰ Začátek: <span className="font-semibold text-slate-700">{new Date(selectedScheduleDetail.startsAt).toLocaleString('cs-CZ')}</span></div>
                    <div>⏰ Konec: <span className="font-semibold text-slate-700">{new Date(selectedScheduleDetail.endsAt).toLocaleString('cs-CZ')}</span></div>
                  </div>
                  <div className="flex justify-end pt-2">
                    <button
                      onClick={() => setSelectedScheduleDetail(null)}
                      className="bg-emerald-700 hover:bg-emerald-800 text-white px-4 py-2 rounded-lg text-sm font-medium transition"
                    >
                      Zavřít
                    </button>
                  </div>
                </div>
              </div>
            )}

            {selectedProgramForSignups && (
              <div className="fixed inset-0 bg-slate-900/50 flex items-center justify-center p-4 z-50">
                <div className="bg-white rounded-xl max-w-xl w-full p-6 shadow-xl max-h-[90vh] overflow-y-auto">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="text-xl font-bold text-slate-800">
                      Jmenný seznam: {selectedProgramForSignups.name}
                    </h3>
                    <button
                      onClick={() => setSelectedProgramForSignups(null)}
                      className="text-slate-500 hover:text-slate-800 font-bold text-lg"
                    >
                      ✕
                    </button>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-slate-100 text-slate-600 uppercase">
                        <tr>
                          <th className="px-3 py-2">Kód</th>
                          <th className="px-3 py-2">Jméno a příjmení</th>
                          <th className="px-3 py-2">Přihlášeno v</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {programSignupsList.length === 0 ? (
                          <tr>
                            <td colSpan={3} className="text-center py-4 text-slate-500">Na tento program zatím není nikdo přihlášen.</td>
                          </tr>
                        ) : (
                          programSignupsList.map((s) => (
                            <tr key={s.registrationId} className="hover:bg-slate-50">
                              <td className="px-3 py-2 font-mono font-semibold">{s.code}</td>
                              <td className="px-3 py-2 font-medium text-slate-800">{s.firstName} {s.lastName}</td>
                              <td className="px-3 py-2 text-slate-500">{new Date(s.signedUpAt).toLocaleString('cs-CZ')}</td>
                            </tr>
                          ))
                        )}
                      </tbody>
                    </table>
                  </div>
                  <div className="mt-6 flex justify-end">
                    <button
                      onClick={() => setSelectedProgramForSignups(null)}
                      className="bg-slate-800 hover:bg-slate-900 text-white px-4 py-2 rounded-lg text-sm font-medium transition"
                    >
                      Zavřít
                    </button>
                  </div>
                </div>
              </div>
            )}

            {showCreateModal && (
              <div className="fixed inset-0 bg-slate-900/50 flex items-center justify-center p-4 z-50">
                <div className="bg-white rounded-xl max-w-lg w-full p-6 shadow-xl max-h-[90vh] overflow-y-auto">
                  <h3 className="text-xl font-bold mb-4 text-slate-800">
                    {isEditing ? 'Úprava akce & pořadatelů (US-F8.1)' : 'Založení nové akce & výběr pořadatelů (US-F8.1)'}
                  </h3>
                  <form onSubmit={handleSaveEvent} className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-slate-700 mb-1">Název akce</label>
                      <input
                        type="text"
                        required
                        value={eventForm.name}
                        onChange={(e) => setEventForm({ ...eventForm, name: e.target.value })}
                        className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                      />
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Datum začátku</label>
                        <input
                          type="date"
                          required
                          value={eventForm.startDate}
                          onChange={(e) => setEventForm({ ...eventForm, startDate: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Datum konce</label>
                        <input
                          type="date"
                          required
                          value={eventForm.endDate}
                          onChange={(e) => setEventForm({ ...eventForm, endDate: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Registrace od</label>
                        <input
                          type="datetime-local"
                          required
                          value={eventForm.registrationOpensAt}
                          onChange={(e) => setEventForm({ ...eventForm, registrationOpensAt: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Registrace do</label>
                        <input
                          type="datetime-local"
                          required
                          value={eventForm.registrationClosesAt}
                          onChange={(e) => setEventForm({ ...eventForm, registrationClosesAt: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Výběr programů od</label>
                        <input
                          type="datetime-local"
                          required
                          value={eventForm.programSelectionOpensAt}
                          onChange={(e) => setEventForm({ ...eventForm, programSelectionOpensAt: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Výběr programů do</label>
                        <input
                          type="datetime-local"
                          required
                          value={eventForm.programSelectionClosesAt}
                          onChange={(e) => setEventForm({ ...eventForm, programSelectionClosesAt: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Kapacita (min. 1)</label>
                        <input
                          type="number"
                          min="1"
                          value={eventForm.capacity}
                          onChange={(e) => setEventForm({ ...eventForm, capacity: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Max. velikost skupiny</label>
                        <input
                          type="number"
                          min="1"
                          value={eventForm.maxGroupSize}
                          onChange={(e) => setEventForm({ ...eventForm, maxGroupSize: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-slate-700 mb-2">Hlavní pořadatelé akce (US-F8.1 - min. 1, UUID)</label>
                      <div className="space-y-2 max-h-40 overflow-y-auto border border-slate-200 rounded-lg p-3 bg-slate-50">
                        {mockPersons.map((p) => {
                          const organizerId = p.userId || '';
                          const isSelected = organizerId ? eventForm.organizerUserIds.includes(organizerId) : false;
                          return (
                            <label key={p.personId} className="flex items-center gap-2 text-sm text-slate-700 cursor-pointer">
                              <input
                                type="checkbox"
                                checked={isSelected}
                                onChange={(e) => {
                                  const checked = e.target.checked;
                                  if (!organizerId) return;
                                  if (checked) {
                                    setEventForm({
                                      ...eventForm,
                                      organizerUserIds: [...eventForm.organizerUserIds, organizerId],
                                    });
                                  } else {
                                    setEventForm({
                                      ...eventForm,
                                      organizerUserIds: eventForm.organizerUserIds.filter((id) => id !== organizerId),
                                    });
                                  }
                                }}
                                className="rounded text-emerald-600 focus:ring-emerald-500"
                              />
                              <span>{p.firstName} {p.lastName} ({p.unit})</span>
                            </label>
                          );
                        })}
                      </div>
                    </div>

                    <div className="flex justify-end gap-3 pt-4 border-t border-slate-100">
                      <button
                        type="button"
                        onClick={() => setShowCreateModal(false)}
                        className="px-4 py-2 text-sm text-slate-600 hover:bg-slate-100 rounded-lg transition"
                      >
                        Zrušit
                      </button>
                      <button
                        type="submit"
                        className="px-4 py-2 text-sm bg-emerald-700 hover:bg-emerald-800 text-white rounded-lg transition font-medium"
                      >
                        {isEditing ? 'Uložit změny' : 'Založit akci'}
                      </button>
                    </div>
                  </form>
                </div>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
