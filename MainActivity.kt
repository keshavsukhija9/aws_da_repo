package com.medicinedetector.app

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Bundle
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import com.medicinedetector.app.databinding.ActivityMainBinding

class MainActivity : AppCompatActivity() {
    
    private lateinit var binding: ActivityMainBinding
    
    private val requestPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { isGranted: Boolean ->
        if (isGranted) {
            openScanActivity()
        } else {
            Toast.makeText(this, "Camera permission is required for QR scanning", Toast.LENGTH_LONG).show()
        }
    }
    
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)
        
        setupUI()
    }
    
    private fun setupUI() {
        binding.btnScanQr.setOnClickListener {
            checkCameraPermissionAndScan()
        }
        
        binding.btnAbout.setOnClickListener {
            // Show about dialog or navigate to about screen
            showAboutInfo()
        }
    }
    
    private fun checkCameraPermissionAndScan() {
        when {
            ContextCompat.checkSelfPermission(
                this,
                Manifest.permission.CAMERA
            ) == PackageManager.PERMISSION_GRANTED -> {
                openScanActivity()
            }
            else -> {
                requestPermissionLauncher.launch(Manifest.permission.CAMERA)
            }
        }
    }
    
    private fun openScanActivity() {
        val intent = Intent(this, ScanActivity::class.java)
        startActivity(intent)
    }
    
    private fun showAboutInfo() {
        androidx.appcompat.app.AlertDialog.Builder(this)
            .setTitle("Medicine Detector")
            .setMessage("This app helps verify the authenticity of medicines by scanning QR codes from medicine packages.\n\nScan the QR code on your medicine package to check if it's genuine or counterfeit.")
            .setPositiveButton("OK") { dialog, _ -> dialog.dismiss() }
            .show()
    }
}