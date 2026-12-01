package __PAQUETE__.configuration;

import __PAQUETE__.configuration.customexception.CustomConflictException;
import __PAQUETE__.configuration.customexception.CustomNotFoundException;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.ProblemDetail;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.ErrorResponse;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.context.request.WebRequest;
import org.springframework.web.servlet.mvc.method.annotation.ResponseEntityExceptionHandler;
// si backend.lombok=true
import lombok.extern.slf4j.Slf4j;
// fin
// si backend.persistencia=jpa
import org.springframework.orm.jpa.JpaSystemException;
// fin
// si backend.lombok=false
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
// fin

import java.util.Objects;
import java.util.stream.Collectors;

/**
 * Controlador de excepciones global para el microservicio __NOMBRE__.
 * Centraliza la gestión de excepciones: respuestas uniformes con la fecha y el campo de
 * mensaje de `api_error.campo_mensaje`. La traza se registra en el log y no sale nunca
 * en la respuesta. Si hay campo de código: NO_ENCONTRADO (404), CONFLICTO (409),
 * DATOS_INVALIDOS (400) y ERROR_INTERNO (500); las excepciones de negocio admiten
 * un código propio. Con campo_codigo null no se publica ese campo.
 * Las excepciones que Spring resuelve con su propio estado (400, 404, 405, 406, 415…)
 * conservan ese estado y sus cabeceras (por ejemplo `Allow` en un 405); solo se sustituye
 * el cuerpo por el contrato de error de la API.
 */
// si backend.lombok=true
@Slf4j
// fin
@RestControllerAdvice
public class ExceptionController extends ResponseEntityExceptionHandler {
// si backend.lombok=false
    private static final Logger log = LoggerFactory.getLogger(ExceptionController.class);
// fin

    /**
     * Maneja cualquier excepción no controlada. Registra la traza en el log (ERROR) y
     * devuelve 500 con un mensaje genérico.
     */
    @ExceptionHandler(Exception.class)
    public final ResponseEntity<ExceptionResponse> handleAllException(Exception ex, WebRequest request) {
        log.error("Excepción interna del servidor no controlada: ", ex);
        ExceptionResponse exceptionResponse = new ExceptionResponse("Error interno del servidor"__CODIGO["ERROR_INTERNO"]__);
        return new ResponseEntity<>(exceptionResponse, HttpStatus.INTERNAL_SERVER_ERROR);
    }

    /**
     * Maneja recursos inexistentes (404), con aviso en el log (WARN).
     */
    @ExceptionHandler(CustomNotFoundException.class)
    public final ResponseEntity<ExceptionResponse> handleCustomNotFoundException(CustomNotFoundException ex, WebRequest request) {
        log.warn("Recurso no encontrado: {}", ex.getMessage());
        ExceptionResponse exceptionResponse = new ExceptionResponse(ex.getMessage()__CODIGO[ex.getCodigo()]__);
        return new ResponseEntity<>(exceptionResponse, HttpStatus.NOT_FOUND);
    }

    /**
     * Maneja conflictos de negocio o datos duplicados (409), con aviso en el log (WARN).
     */
    @ExceptionHandler(CustomConflictException.class)
    public final ResponseEntity<ExceptionResponse> handleCustomConflictException(CustomConflictException ex, WebRequest request) {
        log.warn("Conflicto de negocio detectado: {}", ex.getMessage());
        ExceptionResponse exceptionResponse = new ExceptionResponse(ex.getMessage()__CODIGO[ex.getCodigo()]__);
        return new ResponseEntity<>(exceptionResponse, HttpStatus.CONFLICT);
    }

// si backend.persistencia=jpa
    /**
     * Maneja fallos de persistencia (409 para proteger la integridad transaccional),
     * con la causa raíz registrada en el log (ERROR).
     */
    @ExceptionHandler(JpaSystemException.class)
    public ResponseEntity<ExceptionResponse> handleSQLException(JpaSystemException ex, WebRequest request) {
        log.error("Error del sistema de persistencia (JPA): ", ex);
        ExceptionResponse exceptionResponse = new ExceptionResponse("Error de persistencia"__CODIGO["CONFLICTO"]__);
        return new ResponseEntity<>(exceptionResponse, HttpStatus.CONFLICT);
    }
// fin

    /**
     * Maneja cuerpos JSON inválidos y campos de fecha con formato incorrecto (400).
     */
    @Override
    protected ResponseEntity<Object> handleHttpMessageNotReadable(
            HttpMessageNotReadableException ex, HttpHeaders headers, HttpStatusCode status, WebRequest request) {
        log.warn("Request JSON inválido: {}", ex.getMessage());
        ExceptionResponse exceptionResponse = new ExceptionResponse(
                "La petición no es un JSON válido o un campo de fecha no cumple el formato esperado"__CODIGO["DATOS_INVALIDOS"]__);
        return handleExceptionInternal(ex, exceptionResponse, headers, HttpStatus.BAD_REQUEST, request);
    }

    /**
     * Convierte los errores de validación del request en una respuesta 400 uniforme.
     */
    @Override
    protected ResponseEntity<Object> handleMethodArgumentNotValid(
            MethodArgumentNotValidException ex, HttpHeaders headers, HttpStatusCode status, WebRequest request) {
        log.error("Error de validación: ", ex);
        String messages = ex.getBindingResult()
                .getFieldErrors()
                .stream()
                .map(fieldError -> Objects.requireNonNullElse(
                        fieldError.getDefaultMessage(),
                        "Error de validación"))
                .collect(Collectors.joining(", "));
        ExceptionResponse exceptionResponse = new ExceptionResponse(messages__CODIGO["DATOS_INVALIDOS"]__);
        return handleExceptionInternal(ex, exceptionResponse, headers, HttpStatus.BAD_REQUEST, request);
    }

    /**
     * Sustituye el cuerpo de los errores que Spring resuelve con su propio estado por el
     * contrato de error de la API, conservando el estado y las cabeceras originales
     * (por ejemplo `Allow` en un 405).
     */
    @Override
    protected ResponseEntity<Object> handleExceptionInternal(
            Exception ex, Object body, HttpHeaders headers, HttpStatusCode statusCode, WebRequest request) {
        if (body instanceof ExceptionResponse) {
            return super.handleExceptionInternal(ex, body, headers, statusCode, request);
        }
        if (statusCode.is5xxServerError()) {
            log.error("Error interno resuelto por Spring: ", ex);
        } else {
            log.warn("Petición rechazada ({}): {}", statusCode.value(), ex.getMessage());
        }
        String detail = null;
        if (body instanceof ProblemDetail pd) {
            detail = pd.getDetail();
        } else if (ex instanceof ErrorResponse er) {
            detail = er.getBody().getDetail();
        }
        if (detail == null || detail.isBlank()) {
            HttpStatus status = HttpStatus.resolve(statusCode.value());
            detail = status != null ? status.getReasonPhrase() : "Error en la petición";
        }
        ExceptionResponse nuevoCuerpo = new ExceptionResponse(detail__CODIGO[codigoPorEstado(statusCode)]__);
        return super.handleExceptionInternal(ex, nuevoCuerpo, headers, statusCode, request);
    }

    /**
     * Código del contrato de error para un estado resuelto por Spring.
     */
    protected static String codigoPorEstado(HttpStatusCode statusCode) {
        if (statusCode.value() == 404) {
            return "NO_ENCONTRADO";
        }
        if (statusCode.is4xxClientError()) {
            return "DATOS_INVALIDOS";
        }
        return "ERROR_INTERNO";
    }
}
