
import React, { useState, useEffect } from 'react'
import { getCurrentUser } from '../services/api'

function Dashboard({ onLogout }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadUser()
  }, [])

  const loadUser = async () => {
    try {
      const response = await getCurrentUser()
      setUser(response.user)
    } catch (err) {
      console.error('Failed to load user:', err)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return <div>Loading...</div>
  }

  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <h1>Dashboard</h1>
        <button className="btn" onClick={onLogout}>Logout</button>
      </div>
      <div className="dashboard-content">
        <h2>Welcome, {user?.name}!</h2>
        <p>Email: {user?.email}</p>
        <p>This is your SaaS starter dashboard. Start building your features here!</p>
      </div>
    </div>
  )
}

export default Dashboard
