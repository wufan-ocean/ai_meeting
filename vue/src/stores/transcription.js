import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

const STORAGE_KEY = 'transcription_in_progress'

export const useTranscriptionStore = defineStore('transcription', () => {
  const inProgressFiles = ref({})
  const submittingFiles = ref({})
  
  function loadFromStorage() {
    try {
      const stored = localStorage.getItem(STORAGE_KEY)
      if (stored) {
        inProgressFiles.value = JSON.parse(stored)
      }
    } catch (e) {
      console.error('Failed to load transcription state:', e)
      inProgressFiles.value = {}
    }
  }
  
  function saveToStorage() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(inProgressFiles.value))
    } catch (e) {
      console.error('Failed to save transcription state:', e)
    }
  }
  
  function startSubmitting(fileId) {
    submittingFiles.value[fileId] = true
  }
  
  function finishSubmitting(fileId) {
    delete submittingFiles.value[fileId]
  }
  
  function isSubmitting(fileId) {
    return !!submittingFiles.value[fileId]
  }
  
  function startTranscription(fileId, jobId) {
    inProgressFiles.value[fileId] = {
      jobId,
      startedAt: new Date().toISOString()
    }
    saveToStorage()
  }
  
  function finishTranscription(fileId) {
    if (inProgressFiles.value[fileId]) {
      const newObj = { ...inProgressFiles.value }
      delete newObj[fileId]
      inProgressFiles.value = newObj
      saveToStorage()
    }
  }
  
  function isProcessing(fileId) {
    return !!inProgressFiles.value[fileId]
  }
  
  function getJobId(fileId) {
    return inProgressFiles.value[fileId]?.jobId
  }
  
  function getInProgressFileIds() {
    return Object.keys(inProgressFiles.value)
  }
  
  function clearAll() {
    inProgressFiles.value = {}
    submittingFiles.value = {}
    localStorage.removeItem(STORAGE_KEY)
  }
  
  loadFromStorage()
  
  return {
    inProgressFiles,
    submittingFiles,
    startSubmitting,
    finishSubmitting,
    isSubmitting,
    startTranscription,
    finishTranscription,
    isProcessing,
    getJobId,
    getInProgressFileIds,
    clearAll,
    loadFromStorage
  }
})
