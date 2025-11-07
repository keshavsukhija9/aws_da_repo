package com.medicinedetector.app

import android.content.Intent
import android.os.Bundle
import android.util.Log
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.camera.core.*
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.core.content.ContextCompat
import androidx.lifecycle.lifecycleScope
import com.google.mlkit.vision.barcode.BarcodeScanning
import com.google.mlkit.vision.barcode.common.Barcode
import com.google.mlkit.vision.common.InputImage
import com.medicinedetector.app.databinding.ActivityScanBinding
import com.medicinedetector.app.models.MedicineVerificationResponse
import com.medicinedetector.app.network.ApiClient
import kotlinx.coroutines.launch
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors

class ScanActivity : AppCompatActivity() {
    
    private lateinit var binding: ActivityScanBinding
    private lateinit var cameraExecutor: ExecutorService
    private var imageCapture: ImageCapture? = null
    private var imageAnalyzer: ImageAnalysis? = null
    private var isScanning = true
    
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityScanBinding.inflate(layoutInflater)
        setContentView(binding.root)
        
        setupUI()
        startCamera()
        
        cameraExecutor = Executors.newSingleThreadExecutor()
    }
    
    private fun setupUI() {
        binding.btnBack.setOnClickListener {
            finish()
        }
        
        binding.btnFlash.setOnClickListener {
            toggleFlash()
        }
        
        // Show scanning instructions
        binding.tvInstructions.text = "Position the QR code within the frame to scan"
    }
    
    private fun startCamera() {
        val cameraProviderFuture = ProcessCameraProvider.getInstance(this)
        
        cameraProviderFuture.addListener({
            val cameraProvider: ProcessCameraProvider = cameraProviderFuture.get()
            
            val preview = Preview.Builder()
                .build()
                .also {
                    it.setSurfaceProvider(binding.viewFinder.surfaceProvider)
                }
            
            imageCapture = ImageCapture.Builder().build()
            
            imageAnalyzer = ImageAnalysis.Builder()
                .build()
                .also {
                    it.setAnalyzer(cameraExecutor, QrCodeAnalyzer { qrCode ->
                        if (isScanning) {
                            isScanning = false
                            runOnUiThread {
                                binding.tvInstructions.text = "QR Code detected, verifying..."
                            }
                            verifyQrCode(qrCode)
                        }
                    })
                }
            
            val cameraSelector = CameraSelector.DEFAULT_BACK_CAMERA
            
            try {
                cameraProvider.unbindAll()
                cameraProvider.bindToLifecycle(
                    this, cameraSelector, preview, imageCapture, imageAnalyzer
                )
            } catch (exc: Exception) {
                Log.e(TAG, "Use case binding failed", exc)
                Toast.makeText(this, "Camera initialization failed", Toast.LENGTH_SHORT).show()
            }
            
        }, ContextCompat.getMainExecutor(this))
    }
    
    private fun toggleFlash() {
        // Flash toggle implementation would go here
        Toast.makeText(this, "Flash toggle not implemented yet", Toast.LENGTH_SHORT).show()
    }
    
    private fun verifyQrCode(qrData: String) {
        lifecycleScope.launch {
            try {
                val response = ApiClient.medicineService.verifyQrCode(qrData)
                if (response.isSuccessful) {
                    response.body()?.let { verificationResponse ->
                        navigateToResults(verificationResponse)
                    } ?: run {
                        showError("Invalid response from server")
                    }
                } else {
                    showError("Failed to verify QR code: ${response.code()}")
                }
            } catch (e: Exception) {
                showError("Network error: ${e.message}")
            } finally {
                isScanning = true
                runOnUiThread {
                    binding.tvInstructions.text = "Position the QR code within the frame to scan"
                }
            }
        }
    }
    
    private fun navigateToResults(response: MedicineVerificationResponse) {
        val intent = Intent(this, ResultActivity::class.java).apply {
            putExtra("status", response.status)
            putExtra("message", response.message)
            putExtra("medicine_name", response.batchDetails?.medicineName)
            putExtra("batch_number", response.batchDetails?.batchNumber)
            putExtra("manufacturing_date", response.batchDetails?.manufacturingDate)
            putExtra("expiry_date", response.batchDetails?.expiryDate)
            putExtra("manufacturer_name", response.batchDetails?.manufacturerName)
        }
        startActivity(intent)
        finish()
    }
    
    private fun showError(message: String) {
        runOnUiThread {
            Toast.makeText(this, message, Toast.LENGTH_LONG).show()
        }
    }
    
    override fun onDestroy() {
        super.onDestroy()
        cameraExecutor.shutdown()
    }
    
    private inner class QrCodeAnalyzer(private val onQrCodeDetected: (String) -> Unit) : ImageAnalysis.Analyzer {
        
        private val scanner = BarcodeScanning.getClient()
        
        override fun analyze(imageProxy: ImageProxy) {
            val mediaImage = imageProxy.image
            if (mediaImage != null) {
                val image = InputImage.fromMediaImage(mediaImage, imageProxy.imageInfo.rotationDegrees)
                scanner.process(image)
                    .addOnSuccessListener { barcodes ->
                        barcodes.forEach { barcode ->
                            when (barcode.valueType) {
                                Barcode.TYPE_TEXT, Barcode.TYPE_URL -> {
                                    barcode.rawValue?.let { qrValue ->
                                        onQrCodeDetected(qrValue)
                                    }
                                }
                            }
                        }
                    }
                    .addOnFailureListener {
                        Log.e(TAG, "QR Code scanning failed", it)
                    }
                    .addOnCompleteListener {
                        imageProxy.close()
                    }
            } else {
                imageProxy.close()
            }
        }
    }
    
    companion object {
        private const val TAG = "ScanActivity"
    }
}